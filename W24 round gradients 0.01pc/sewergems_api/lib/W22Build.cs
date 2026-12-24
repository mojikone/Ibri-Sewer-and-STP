using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Collections.Generic;
using System.Globalization;
using Haestad.Domain;
using Haestad.Support.Support;
using OpenFlows.StormSewer.Domain;
using OpenFlows.StormSewer.Domain.ModelingElements;
using OpenFlows.StormSewer.Domain.ModelingElements.NetworkElements;

// W22 (register _BRAIN/MODEL_FIXES_12_MODELS.md): the corrected layout put into the model before FinalBuild.Apply.
// w22_manholes.csv: id,new,template,x,y,ground  - every manhole of the layout; new = 1 is created by copying every
//   writable input of the template manhole (structure, headloss ...), then placed; existing ones are moved and re-grounded.
// w22_conduits.csv: id,new,template,start,stop,length,size - every pipe; new = 1 is created by copying every writable input
//   of its parent conduit (section, material, roughness, catalogue size ...); every pipe is re-joined start = upstream
//   manhole, stop = downstream (8,712 were stored the other way), drawn straight, its length set.
// Returns the map file id -> model id (new elements get model ids), written to w22_idmap.csv for FinalBuild's inputs.
public static class W22Build
{
    static readonly CultureInfo CI = CultureInfo.InvariantCulture;
    static double D(string s) { return double.Parse(s, CI); }
    static readonly HashSet<string> SKIP = new HashSet<string> {
        "StartNode", "StopNode", "Label", "Length", "IsUserDefinedLength", "StartInvert", "StopInvert", "SetInvertToStart",
        "SetInvertToStop", "Points", "Id", "GroundElevation", "RimElevation", "InvertElevation", "SetRimToGroundElevation" };

    static List<Dictionary<string, string>> Csv(string path)
    {
        var lines = File.ReadAllLines(path); var head = lines[0].Split(',');
        var res = new List<Dictionary<string, string>>();
        foreach (var l in lines.Skip(1))
        {
            if (l.Trim().Length == 0) continue;
            var p = l.Split(','); var d = new Dictionary<string, string>();
            for (int i = 0; i < head.Length; i++) d[head[i]] = i < p.Length ? p[i] : "";
            res.Add(d);
        }
        return res;
    }

    // copy every readable and writable property of src's input onto dst's input (same interface), skipping geometry,
    // topology and levels; returns how many were copied
    static int CopyInputs(object src, object dst, Type iface, TextWriter log, bool verbose)
    {
        int n = 0;
        if (iface == null) iface = src.GetType();
        var props = new[] { iface }.Concat(iface.GetInterfaces()).SelectMany(t => t.GetProperties())
            .GroupBy(p => p.Name).Select(g => g.First()).ToList();
        foreach (var p in props)
        {
            if (!p.CanRead || !p.CanWrite || SKIP.Contains(p.Name) || p.GetIndexParameters().Length > 0) continue;
            try { p.SetValue(dst, p.GetValue(src, null), null); n++; if (verbose) log.WriteLine("    copied {0}", p.Name); }
            catch (Exception e) { if (verbose) log.WriteLine("    copy {0}: {1}", p.Name, e.InnerException != null ? e.InnerException.Message : e.Message); }
        }
        return n;
    }

    public static int CopyInputsPublic(object src, object dst, TextWriter log) { return CopyInputs(src, dst, null, log, false); }

    // the other inputs (final_sg_inputs.py) rewritten from file ids to model ids into dir\mapped
    public static string Remap(string dir, Dictionary<int, int> map, TextWriter log)
    {
        string o = Path.Combine(dir, "mapped"); Directory.CreateDirectory(o);
        var cols = new Dictionary<string, string[]> {
            { "conduits.csv", new[] { "id" } }, { "manholes.csv", new[] { "id" } }, { "outfalls.csv", new[] { "id" } },
            { "lifts.csv", new[] { "station_id", "cut_id" } }, { "transfers.csv", new[] { "receiver_id" } },
            { "joins.csv", new[] { "outfall_id", "receiver_id" } } };
        foreach (var kv in cols)
        {
            var lines = File.ReadAllLines(Path.Combine(dir, kv.Key)); var head = lines[0].Split(',');
            var idx = kv.Value.Select(c => Array.IndexOf(head, c)).Where(i => i >= 0).ToArray(); int changed = 0;
            for (int k = 1; k < lines.Length; k++)
            {
                if (lines[k].Trim().Length == 0) continue;
                var p = lines[k].Split(',');
                foreach (var i in idx) { int v, w; if (int.TryParse(p[i], out v) && map.TryGetValue(v, out w) && w != v) { p[i] = w.ToString(); changed++; } }
                lines[k] = string.Join(",", p);
            }
            File.WriteAllLines(Path.Combine(o, kv.Key), lines); log.WriteLine("  remapped {0}: {1} ids", kv.Key, changed);
        }
        return o;
    }

    public static Dictionary<int, int> Apply(IStormSewerModel m, string dir, TextWriter log, bool verbose)
    {
        var net = m.Network;
        var cat = SizeCheck.Catalogue(m);
        var conduits = net.Conduits.Elements().ToDictionary(c => c.Id);
        var manholes = net.Manholes.Elements().ToDictionary(e => e.Id);
        var outfalls = net.Outfalls.Elements().ToDictionary(e => e.Id);
        var guidOf = new Dictionary<string, Guid>();
        foreach (var c in conduits.Values)
        {
            string k = c.Input.Size.ToString().ToLowerInvariant();
            if (cat.ContainsKey(k) && !guidOf.ContainsKey(cat[k].Item1)) guidOf[cat[k].Item1] = c.Input.Size;
        }
        foreach (var kv in cat) if (!guidOf.ContainsKey(kv.Value.Item1)) guidOf[kv.Value.Item1] = new Guid(kv.Key);

        var idmap = new Dictionary<int, int>();
        var mh = new Dictionary<int, IManhole>(manholes);         // file id -> element
        int made = 0, moved = 0, copied = 0;
        foreach (var r in Csv(Path.Combine(dir, "w22_manholes.csv")))
        {
            int id = int.Parse(r["id"]); double x = D(r["x"]), y = D(r["y"]), g = D(r["ground"]);
            IManhole h;
            if (r["new"] == "1")
            {
                var t = manholes[int.Parse(r["template"])];
                h = net.Manholes.Create(); copied += CopyInputs(t.Input, h.Input, null, log, made == 0 && verbose);
                ((IEditLabeled)h).Label = "W22-" + id; made++;
            }
            else { if (!manholes.TryGetValue(id, out h)) continue; moved++; }
            h.Input.SetPoint(new GeometryPoint(x, y)); h.Input.GroundElevation = g; h.Input.SetRimToGroundElevation = true;
            mh[id] = h; idmap[id] = h.Id;
        }
        log.WriteLine("  W22 manholes: {0} created ({1} inputs copied), {2} placed", made, copied, moved);
        int cm = 0, ce = 0, cc = 0;
        var used = new HashSet<int>();
        foreach (var r in Csv(Path.Combine(dir, "w22_conduits.csv")))
        {
            int id = int.Parse(r["id"]); IConduit c;
            if (r["new"] == "1")
            {
                var t = conduits[int.Parse(r["template"])];
                c = net.Conduits.Create(); cc += CopyInputs(t.Input, c.Input, null, log, cm == 0 && verbose);
                ((IEditLabeled)c).Label = "W22-" + id; cm++;
            }
            else { c = conduits[int.Parse(r["template"])]; ce++; }
            used.Add(c.Id);
            var i = c.Input; int sa = int.Parse(r["start"]), sb = int.Parse(r["stop"]);
            GeometryPoint pa, pb; IManhole ha, hb; IOutfall oa, ob;
            if (mh.TryGetValue(sa, out ha)) { i.StartNode = ha; pa = ha.Input.GetPoint(); }
            else { oa = outfalls[sa]; i.StartNode = oa; pa = oa.Input.GetPoint(); }
            if (mh.TryGetValue(sb, out hb)) { i.StopNode = hb; pb = hb.Input.GetPoint(); }
            else { ob = outfalls[sb]; i.StopNode = ob; pb = ob.Input.GetPoint(); }
            i.SetPoints(new List<GeometryPoint> { new GeometryPoint(pa.X, pa.Y), new GeometryPoint(pb.X, pb.Y) });
            i.IsUserDefinedLength = true; i.Length = D(r["length"]);
            i.Size = guidOf[r["size"]];
            idmap[id] = c.Id;
        }
        int off = 0;
        foreach (var c in conduits.Values) if (!used.Contains(c.Id) && c.Input.IsActive) { c.Input.IsActive = false; off++; }
        log.WriteLine("  W22 conduits: {0} created ({1} inputs copied), {2} re-joined, {3} left over switched off", cm, cc, ce, off);
        using (var w = new StreamWriter(Path.Combine(dir, "w22_idmap.csv")))
        {
            w.WriteLine("file_id,model_id");
            foreach (var kv in idmap) w.WriteLine("{0},{1}", kv.Key, kv.Value);
        }
        return idmap;
    }
}
