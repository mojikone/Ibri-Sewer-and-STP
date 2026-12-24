// W23 R2 (engineer, 2026-12-24): SewerGEMS's own tractive stress check off; the sewers that were laid out but not designed say so in their notes.
using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;
using Haestad.Domain;
using Haestad.Domain.ModelingObjects;
using OpenFlows.StormSewer.Domain;
public static class W23R2
{
    public const string Reason = "Laid out, not designed because of the terrain";
    // the design constraint "Include Tractive Stress Design", the system switch (no pipe in use has constraints of its own); the 1 Pa value stays
    public static void StressCheckOff(IStormSewerModel m, TextWriter log)
    {
        var dds = m.DomainDataSet; int at = dds.DomainDataSetType().AlternativeType("Design").Id; var am = dds.AlternativeManager(at);
        foreach (IModelingElement a in am.Elements())
        {
            var s = am.SystemRecordField("Design_SystemIncludeTractiveStressDesign"); object was = s.GetValue(a.Id); ((IEditField)s).SetValue(a.Id, false);
            log.WriteLine("  design constraints '{0}': system {1} -> {2}", a.Label, was, s.GetValue(a.Id));
            if (Convert.ToBoolean(s.GetValue(a.Id))) throw new Exception("the check is still on");
        }
    }
    static bool Mark(IModelingElement e) { string c = e.Notes ?? ""; if (c.StartsWith(Reason)) return false; e.Notes = c.Length > 0 ? Reason + " | " + c : Reason; return true; }
    // the switched-off sewers of the original layout; not the old rising mains of the five lifts (-RM) nor the three loose manholes (O#-M#)
    public static void NotDesigned(IStormSewerModel m, string csv, TextWriter log)
    {
        var ci = CultureInfo.InvariantCulture; var other = new List<string>(); int p = 0, h = 0; double len = 0;
        using (var w = new StreamWriter(csv, false, new UTF8Encoding(false)))
        {
            w.WriteLine("type,id,label,start,stop,length_m,x,y");
            foreach (var c in m.Network.Conduits.Elements().Where(c => !c.Input.IsActive).ToList())
            {
                if (c.Label.EndsWith("-RM")) { other.Add(c.Label); continue; }
                Mark(m.DomainDataSet.DomainElementManager(3).Element(c.Id)); p++; len += c.Input.Length;
                w.WriteLine(string.Join(",", "pipe", c.Id.ToString(ci), c.Label, c.Input.StartNode.Label, c.Input.StopNode.Label, c.Input.Length.ToString("0.0", ci), "", ""));
            }
            foreach (var n in m.Network.Manholes.Elements().Where(n => !n.Input.IsActive).ToList())
            {
                if (Regex.IsMatch(n.Label, @"^O\d+-M")) { other.Add(n.Label); continue; }
                Mark(m.DomainDataSet.DomainElementManager(1).Element(n.Id)); h++; var g = n.Input.GetPoint();
                w.WriteLine(string.Join(",", "manhole", n.Id.ToString(ci), n.Label, "", "", "", g.X.ToString("0.00", ci), g.Y.ToString("0.00", ci)));
            }
        }
        log.WriteLine("  marked as not designed: {0} pipes ({1:n0} m), {2} manholes; other switched-off elements left as they were: {3}", p, len, h, string.Join(", ", other));
    }
}
