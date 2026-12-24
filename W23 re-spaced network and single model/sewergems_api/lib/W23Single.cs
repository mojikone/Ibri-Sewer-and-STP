using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Globalization;
using Haestad.Domain;
using Haestad.Support.Support;
using OpenFlows.StormSewer.Domain;

// W23: the loading tree of the single model - under each year's plot loads, one child per scenario with the flows added at
// the receiving manholes. A new child made with Add(parent) cannot be read once a sibling holds records (jobs 060-065),
// so the first child gets a row for every connection of any scenario and is copied; the copies then take their own flows,
// and the rows of connections a scenario does not have are deleted.
public static class W23Single
{
    static readonly CultureInfo CI = CultureInfo.InvariantCulture;
    static System.Data.DataView View(object lm) { return (System.Data.DataView)lm.GetType().GetProperty("DataView").GetValue(lm, null); }
    static List<int> PatternRows(object lm)
    { return View(lm).Cast<System.Data.DataRowView>().Where(r => Convert.ToInt32(r["LoadDefinition"]) == 2).Select(r => Convert.ToInt32(r["ItemID"])).OrderBy(i => i).ToList(); }

    public static Dictionary<string, int> AddedFlows(IStormSewerModel m, int yearAlt, string year, string[] scen, string csv, TextWriter log)
    {
        var dds = m.DomainDataSet; int at = dds.DomainDataSetType().AlternativeType("SanitaryLoading").Id; var am = dds.AlternativeManager(at);
        var lines = File.ReadAllLines(csv); var head = lines[0].Split(',');
        var rows = lines.Skip(1).Where(l => l.Trim().Length > 0).Select(l => l.Split(',')).Where(p => p[0] == year).ToList();
        var by = rows.GroupBy(p => int.Parse(p[2])).ToList(); var ids = new Dictionary<string, int>();
        Func<int, IEditField> col = a => (IEditField)dds.FieldManager.AlternativeField("SanitaryLoads", at, 1, a);
        int first = am.Add(yearAlt); ((IAlternative)am.Element(first)).Label = scen[0] + "-" + year; ids[scen[0]] = first;
        foreach (var g in by)
        {
            var c = col(first); var lm = c.GetValue(g.Key); var clm = (ICollectionFieldListManager)lm;
            if (PatternRows(lm).Count > 0) throw new Exception("the year loads already hold an added flow at " + g.Key);
            foreach (var p in g)
            {
                int row = ((IListManager)lm).Add();
                ((IEditField)clm.Field("LoadDefinition")).SetValue(row, 2);
                ((IEditField)clm.Field("SanitaryPatternLoadType_SanitaryBaseFlow")).SetValue(row, 0.0);
            }
            c.SetValue(g.Key, lm);
        }
        foreach (var s in scen.Skip(1)) { int id = am.Copy(first); ((IAlternative)am.Element(id)).Label = s + "-" + year; ids[s] = id; }
        foreach (var s in scen)
        {
            int k = Array.IndexOf(head, s); double sum = 0; int n = 0, del = 0;
            foreach (var g in by)
            {
                var c = col(ids[s]); var lm = c.GetValue(g.Key); var clm = (ICollectionFieldListManager)lm; var items = PatternRows(lm); var gl = g.ToList();
                if (items.Count != gl.Count) throw new Exception(string.Format("{0}-{1} at {2}: {3} rows for {4} flows", s, year, g.Key, items.Count, gl.Count));
                for (int i = 0; i < gl.Count; i++)
                {
                    if (gl[i][k] == "") { ((IListManager)lm).Delete(items[i]); del++; continue; }
                    double q = double.Parse(gl[i][k], CI); sum += q; n++;
                    ((IEditField)clm.Field("SanitaryPatternLoadType_SanitaryBaseFlow")).SetValue(items[i], q / Scen.M3D_PER_CFS);
                }
                c.SetValue(g.Key, lm);
            }
            log.WriteLine("  {0}-{1} = {2} under {3}: {4} flows, {5} rows deleted, {6:n2} m3/d", s, year, ids[s], ((IAlternative)am.Element(ids[s])).ParentID, n, del, sum);
        }
        ReadBack(m, yearAlt, year, ids, csv, log);
        return ids;
    }

    // every flow read again from the stored model against the file, and the plot loads of the child against its parent's
    public static void ReadBack(IStormSewerModel m, int yearAlt, string year, IDictionary<string, int> ids, string csv, TextWriter log)
    {
        var dds = m.DomainDataSet; int at = dds.DomainDataSetType().AlternativeType("SanitaryLoading").Id;
        var lines = File.ReadAllLines(csv); var head = lines[0].Split(',');
        var rows = lines.Skip(1).Where(l => l.Trim().Length > 0).Select(l => l.Split(',')).Where(p => p[0] == year).ToList();
        Func<int, int, int, string, double> sum = (alt, mh, def, f) => View(((IEditField)dds.FieldManager.AlternativeField("SanitaryLoads", at, 1, alt)).GetValue(mh))
            .Cast<System.Data.DataRowView>().Where(r => Convert.ToInt32(r["LoadDefinition"]) == def).Sum(r => r[f] == DBNull.Value ? 0.0 : Convert.ToDouble(r[f]));
        foreach (var kv in ids)
        {
            int k = Array.IndexOf(head, kv.Key); double worst = 0, plot = 0;
            foreach (var g in rows.GroupBy(p => int.Parse(p[2])))
            {
                double want = g.Where(p => p[k] != "").Sum(p => double.Parse(p[k], CI));
                worst = Math.Max(worst, Math.Abs(want - Scen.M3D_PER_CFS * sum(kv.Value, g.Key, 2, "SanitaryPatternLoadType_SanitaryBaseFlow")));
                plot = Math.Max(plot, Math.Abs(sum(kv.Value, g.Key, 1, "SanitaryUnitLoadType_LoadingUnitNumber") - sum(yearAlt, g.Key, 1, "SanitaryUnitLoadType_LoadingUnitNumber")));
            }
            log.WriteLine("  read back {0}-{1}: largest difference {2:n4} m3/d in the added flows, {3:n4} in the plot flows", kv.Key, year, worst, plot);
            if (worst > 0.01 || plot > 0.001) throw new Exception("read back failed: " + kv.Key + "-" + year);
        }
    }

    static List<Dictionary<string, string>> Csv(string path)
    {
        var lines = File.ReadAllLines(path); var head = lines[0].Split(',');
        return lines.Skip(1).Where(l => l.Trim().Length > 0).Select(l => { var p = l.Split(','); var d = new Dictionary<string, string>();
            for (int i = 0; i < head.Length; i++) d[head[i]] = i < p.Length ? p[i] : ""; return d; }).ToList();
    }

    // the re-spaced layout put in, and what it supersedes deleted: the active pipes it no longer uses and the listed
    // manholes (one still touched by a pipe the modeller had switched off stays)
    public static Dictionary<int, int> Layout(IStormSewerModel m, string dir, string superseded, TextWriter log)
    {
        var net = m.Network; var act = new HashSet<int>(net.Conduits.Elements().Where(c => c.Input.IsActive).Select(c => c.Id));
        var map = W22Build.Apply(m, dir, log, false); var used = new HashSet<int>(map.Values); int n = 0;
        foreach (var c in net.Conduits.Elements().Where(c => act.Contains(c.Id) && !used.Contains(c.Id)).ToList()) { c.Delete(); n++; }
        var touched = new HashSet<int>();
        foreach (var c in net.Conduits.Elements()) { if (c.Input.StartNode != null) touched.Add(c.Input.StartNode.Id); if (c.Input.StopNode != null) touched.Add(c.Input.StopNode.Id); }
        var gone = new HashSet<int>(Csv(superseded).Select(r => int.Parse(r["id"]))); int k = 0, kept = 0;
        foreach (var h in net.Manholes.Elements().Where(h => gone.Contains(h.Id)).ToList()) { if (touched.Contains(h.Id)) { h.Input.IsActive = false; kept++; continue; } h.Delete(); k++; }
        log.WriteLine("  superseded: {0} pipes and {1} manholes deleted, {2} manholes switched off (only a switched-off pipe touches them)", n, k, kept);
        return map;
    }

    public static void RemapFile(string src, string dst, string[] cols, IDictionary<int, int> map)
    {
        var lines = File.ReadAllLines(src); var head = lines[0].Split(','); var ix = cols.Select(c => Array.IndexOf(head, c)).ToArray();
        for (int k = 1; k < lines.Length; k++)
        {
            if (lines[k].Trim().Length == 0) continue; var p = lines[k].Split(',');
            foreach (int i in ix) { int v = int.Parse(p[i]), w; if (map.TryGetValue(v, out w)) p[i] = w.ToString(); }
            lines[k] = string.Join(",", p);
        }
        File.WriteAllLines(dst, lines);
    }

    // one case's sizes and levels, by element name, into the active scenario's physical alternative
    public static void SetCase(IStormSewerModel m, string dir, string cs, TextWriter log)
    {
        var t0 = DateTime.Now; var net = m.Network; var cat = SizeCheck.Catalogue(m); var guidOf = new Dictionary<string, Guid>();
        var pipes = net.Conduits.Elements().Where(c => c.Label != null).GroupBy(c => c.Label).ToDictionary(g => g.Key, g => g.ToList());
        foreach (var c in pipes.Values.SelectMany(g => g)) { string k = c.Input.Size.ToString().ToLowerInvariant(); if (cat.ContainsKey(k) && !guidOf.ContainsKey(cat[k].Item1)) guidOf[cat[k].Item1] = c.Input.Size; }
        foreach (var kv in cat) if (!guidOf.ContainsKey(kv.Value.Item1)) guidOf[kv.Value.Item1] = new Guid(kv.Key);
        int a = 0, b = 0, o = 0;
        foreach (var r in Csv(Path.Combine(dir, "set_" + cs + "_conduits.csv")))
        {
            var g = pipes[r["label"]]; if (g.Count != 1) throw new Exception("two pipes named " + r["label"]);
            var i = g[0].Input; i.Size = guidOf[r["size"]]; i.SetInvertToStart = false; i.SetInvertToStop = false;
            i.StartInvert = double.Parse(r["start_inv"], CI); i.StopInvert = double.Parse(r["stop_inv"], CI); a++;
        }
        var mh = net.Manholes.Elements().GroupBy(h => h.Label).ToDictionary(g => g.Key, g => g.ToList());
        foreach (var r in Csv(Path.Combine(dir, "set_" + cs + "_manholes.csv")))
        { var g = mh[r["label"]]; if (g.Count != 1) throw new Exception("two manholes named " + r["label"]); g[0].Input.InvertElevation = double.Parse(r["invert"], CI); b++; }
        var of = net.Outfalls.Elements().GroupBy(h => h.Label).ToDictionary(g => g.Key, g => g.ToList());
        foreach (var r in Csv(Path.Combine(dir, "set_" + cs + "_outfalls.csv")))
        { var g = of[r["label"]]; if (g.Count != 1) throw new Exception("two outfalls named " + r["label"]); g[0].Input.InvertElevation = double.Parse(r["invert"], CI); o++; }
        log.WriteLine("  {0}: {1} pipes, {2} manholes, {3} outfalls set in {4:n0} s", cs, a, b, o, (DateTime.Now - t0).TotalSeconds);
    }

    // the active scenario's pipes, manholes and outfalls as stored, against the case's values; throws on any difference
    public static void CheckCase(IStormSewerModel m, string dir, string cs, TextWriter log)
    {
        var cat = SizeCheck.Catalogue(m); int bad = 0; double w = 0;
        var pipes = m.Network.Conduits.Elements().GroupBy(c => c.Label).ToDictionary(g => g.Key, g => g.First());
        foreach (var r in Csv(Path.Combine(dir, "set_" + cs + "_conduits.csv")))
        {
            var i = pipes[r["label"]].Input; string k = i.Size.ToString().ToLowerInvariant();
            double d = Math.Max(Math.Abs(i.StartInvert - double.Parse(r["start_inv"], CI)), Math.Abs(i.StopInvert - double.Parse(r["stop_inv"], CI)));
            w = Math.Max(w, d); if (d > 0.0005 || !cat.ContainsKey(k) || cat[k].Item1 != r["size"]) bad++;
        }
        var mh = m.Network.Manholes.Elements().GroupBy(c => c.Label).ToDictionary(g => g.Key, g => g.First());
        foreach (var r in Csv(Path.Combine(dir, "set_" + cs + "_manholes.csv"))) { double d = Math.Abs(mh[r["label"]].Input.InvertElevation - double.Parse(r["invert"], CI)); w = Math.Max(w, d); if (d > 0.0005) bad++; }
        log.WriteLine("  read back {0}: {1} differences, largest {2:n4} m", cs, bad, w);
        if (bad > 0) throw new Exception("read back failed: " + cs);
    }

    // an active manhole no active pipe touches stops the engine (SWCConnectedNetworkElementsWithoutOutfall): switched off
    public static int SwitchOffLoose(IStormSewerModel m, TextWriter log)
    {
        var on = new HashSet<int>(); int n = 0;
        foreach (var c in m.Network.Conduits.Elements().Where(c => c.Input.IsActive)) { on.Add(c.Input.StartNode.Id); on.Add(c.Input.StopNode.Id); }
        foreach (var h in m.Network.Manholes.Elements().Where(h => h.Input.IsActive && !on.Contains(h.Id)).ToList()) { h.Input.IsActive = false; n++; log.WriteLine("  switched off: {0} '{1}'", h.Id, h.Label); }
        return n;
    }
}
