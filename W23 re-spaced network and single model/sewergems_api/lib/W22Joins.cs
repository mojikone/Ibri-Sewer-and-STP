using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Globalization;
using Haestad.Domain;
using Haestad.Support.Support;
using OpenFlows.StormSewer.Domain;
using OpenFlows.StormSewer.Domain.ModelingElements.NetworkElements;

// W22 (engineer 2026-12-24: "all as gravity joins"): the five gravity joins built as sewers. Each joined outfall becomes a
// manhole (inputs copied from the receiving manhole, as W22Build), its arriving pipes re-joined to it, the outfall deleted;
// a sewer (inputs copied from the arriving pipe) runs to the receiving manhole at the design size and inverts; the
// transfer rows (pattern loads) at the receiving manholes are deleted from the given sanitary alternatives.
// Input w22_joins.csv (py side). Infiltration on the new sewers: W22Infil afterwards.
public static class W22Joins
{
    static readonly CultureInfo CI = CultureInfo.InvariantCulture;
    static double D(string s) { return double.Parse(s, CI); }

    public static void Apply(IStormSewerModel m, string csv, IList<int> sanitaryAlts, TextWriter log)
    {
        var net = m.Network; var cat = SizeCheck.Catalogue(m);
        var guidOf = new Dictionary<string, Guid>();
        foreach (var c in net.Conduits.Elements())
        { string k = c.Input.Size.ToString().ToLowerInvariant(); if (cat.ContainsKey(k) && !guidOf.ContainsKey(cat[k].Item1)) guidOf[cat[k].Item1] = c.Input.Size; }
        var lines = File.ReadAllLines(csv); var head = lines[0].Split(',');
        var receivers = new List<int>();
        foreach (var l in lines.Skip(1))
        {
            if (l.Trim().Length == 0) continue;
            var p = l.Split(','); var r = new Dictionary<string, string>(); for (int i = 0; i < head.Length; i++) r[head[i]] = p[i];
            var of = net.Outfalls.Elements().First(e => e.Id == int.Parse(r["outfall_id"]));
            var rc = net.Manholes.Elements().First(e => e.Id == int.Parse(r["receiver_id"]));
            var tm = net.Manholes.Elements().First(e => e.Id == int.Parse(r["template_manhole"]));
            var tc = net.Conduits.Elements().First(e => e.Id == int.Parse(r["template_conduit"]));
            double x = D(r["x"]), y = D(r["y"]);
            var h = net.Manholes.Create();
            W22Build.CopyInputsPublic(tm.Input, h.Input, log);
            h.Input.SetPoint(new GeometryPoint(x, y)); h.Input.GroundElevation = D(r["ground"]); h.Input.SetRimToGroundElevation = true;
            h.Input.InvertElevation = D(r["up_inv"]);
            int moved = 0;
            foreach (var c in net.Conduits.Elements())
            {
                if (c.Input.StopNode != null && c.Input.StopNode.Id == of.Id) { c.Input.StopNode = h; moved++; }
                if (c.Input.StartNode != null && c.Input.StartNode.Id == of.Id) { c.Input.StartNode = h; moved++; }
            }
            string ofLabel = of.Label; int ofId = of.Id;
            of.Delete();
            ((IEditLabeled)h).Label = r["mh_label"];
            var nc = net.Conduits.Create(); W22Build.CopyInputsPublic(tc.Input, nc.Input, log);
            var i2 = nc.Input; var rp = rc.Input.GetPoint();
            i2.StartNode = h; i2.StopNode = rc; i2.IsActive = true;
            i2.SetPoints(new List<GeometryPoint> { new GeometryPoint(x, y), new GeometryPoint(rp.X, rp.Y) });
            i2.IsUserDefinedLength = true; i2.Length = D(r["length"]); i2.Size = guidOf[r["size"]];
            i2.SetInvertToStart = false; i2.SetInvertToStop = false; i2.StartInvert = D(r["up_inv"]); i2.StopInvert = D(r["dn_inv"]);
            ((IEditLabeled)nc).Label = r["pipe_label"];
            receivers.Add(rc.Id);
            log.WriteLine("  join {0}: outfall {1} '{2}' -> manhole {3} ({4} pipes re-joined), sewer {5} {6} {7} m to {8}",
                r["mh_label"], ofId, ofLabel, h.Id, moved, nc.Id, r["size"], r["length"], rc.Label);
        }
        var dds = m.DomainDataSet; int sat = dds.DomainDataSetType().AlternativeType("SanitaryLoading").Id;
        foreach (int sa in sanitaryAlts)
        {
            var col = (IEditField)dds.FieldManager.AlternativeField("SanitaryLoads", sat, 1, sa); int n = 0;
            foreach (int id in receivers)
            {
                var lm = col.GetValue(id); if (lm == null) continue;
                var dv = (System.Data.DataView)lm.GetType().GetProperty("DataView").GetValue(lm, null);
                var rows = dv.Cast<System.Data.DataRowView>().Where(q => Convert.ToInt32(q["LoadDefinition"]) == 2).Select(q => Convert.ToInt32(q["ItemID"])).ToList();
                var mi = lm.GetType().GetMethods().First(q => q.Name == "Delete" && q.GetParameters().Length == 1 && q.GetParameters()[0].ParameterType == typeof(int));
                foreach (var it in rows) { mi.Invoke(lm, new object[] { it }); n++; }
                col.SetValue(id, lm);
            }
            log.WriteLine("  sanitary alternative {0}: {1} transfer rows deleted at the join receivers", sa, n);
        }
    }
}
