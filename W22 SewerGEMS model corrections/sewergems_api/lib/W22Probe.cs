using System;
using System.IO;
using System.Linq;
using System.Collections;
using System.Collections.Generic;
using Haestad.Domain;
using Haestad.Support.Support;
using OpenFlows.StormSewer.Domain;

// W22: read-only - the design constraint fields of a scenario's Design alternative (system record and per element type)
// and the calculation options' constraint-related fields, with value histograms. Nothing is saved.
public static class W22Probe
{
    static string Hist(IDictionary vals, int top)
    {
        var h = new Dictionary<string, int>();
        foreach (DictionaryEntry e in vals) { var k = Convert.ToString(e.Value, System.Globalization.CultureInfo.InvariantCulture); h[k] = h.ContainsKey(k) ? h[k] + 1 : 1; }
        return string.Join("; ", h.OrderByDescending(kv => kv.Value).Take(top).Select(kv => "'" + kv.Key + "' x" + kv.Value)) + (h.Count > top ? " (+" + (h.Count - top) + " more)" : "");
    }
    public static void Run(IStormSewerModel m, string scenarioLabel, TextWriter log)
    {
        var dds = m.DomainDataSet; var dst = dds.DomainDataSetType(); var fm = dds.FieldManager;
        var s = dds.ScenarioManager.Elements().Cast<IScenario>().First(x => x.Label == scenarioLabel);
        foreach (var tn in new[] { "Design", "Physical", "InfiltrationAndInflow", "SanitaryLoading" })
            log.WriteLine("{0} = {1}", tn, s.AlternativeID(tn));
        var at = dst.AlternativeType("Design"); int alt = s.AlternativeID("Design"); var am = dds.AlternativeManager(at.Id);
        log.WriteLine("== Design alternative {0} system record", alt);
        foreach (IField f in fm.SystemRecordFields(at.Id))
        {
            object v; try { v = am.SystemRecordField(f.Name).GetValue(alt); } catch (Exception ex) { v = "<" + ex.GetType().Name + ">"; }
            log.WriteLine("   {0} [{1}] = {2}", f.Name, f.FieldDataType, v);
            if (v != null && v.GetType().GetProperty("DataView") != null) { try { Probe.DumpTable(v, log); } catch { } }
        }
        foreach (int et in new[] { 1, 3, 4, 5 })
        {
            log.WriteLine("== Design fields on element type {0}", et);
            FieldCollection fc; try { fc = fm.AlternativeFields(at.Id, et, alt); } catch (Exception ex) { log.WriteLine("  " + ex.Message); continue; }
            foreach (IField f in fc)
            {
                if (f.FieldDataType == FieldDataType.Collection || f.FieldDataType == FieldDataType.LongBinary) { log.WriteLine("   {0} (collection)", f.Name); continue; }
                try { log.WriteLine("   {0}: {1}", f.Name, Hist(f.GetValues(), 5)); } catch (Exception ex) { log.WriteLine("   {0}: <{1}>", f.Name, ex.GetType().Name); }
            }
        }
        var ct = dst.SupportElementType("CalculationOptions");
        log.WriteLine("== calculation options 279786 fields (constraint-like)");
        foreach (IField f in fm.SupportElementFields(ct.Id))
        {
            if (!System.Text.RegularExpressions.Regex.IsMatch(f.Name, "Constr|Design|Slope|Cover|Tractive|Velocity|Warn|Check", System.Text.RegularExpressions.RegexOptions.IgnoreCase)) continue;
            object v; try { v = f.GetValue(279786); } catch (Exception ex) { v = "<" + ex.GetType().Name + ">"; }
            log.WriteLine("   {0} = {1}", f.Name, v);
        }
    }
}
