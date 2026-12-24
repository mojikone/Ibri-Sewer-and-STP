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
            int k = Array.IndexOf(head, s); double sum = 0, back = 0; int n = 0, del = 0;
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
}
