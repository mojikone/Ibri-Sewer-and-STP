// W24 R4 (engineer, 2026-12-27: "it is ok as long as it is HDPE. just adjust the material so it appears correctly"): the pipe material text, nothing else.
using System;
using System.Collections;
using System.Globalization;
using System.IO;
using System.Linq;
using Haestad.Domain;
using Haestad.Domain.ModelingObjects;
using OpenFlows.StormSewer.Domain;
public static class W24Material
{
    // the catalogue entry in use: its material and its name; sizes, inside diameters and roughness are not touched
    public static int Catalogue(IStormSewerModel m, string from, string to, TextWriter log)
    {
        var dds = m.DomainDataSet; var st = dds.DomainDataSetType().SupportElementType("CatalogConduit"); int n = 0;
        var f = (IEditField)dds.FieldManager.SupportElementField("CatalogConduit_Material", st.Id);
        foreach (IModelingElement el in dds.SupportElementManager(st.Id).Elements())
        {
            string was = Convert.ToString(f.GetValue(el.Id)), lab = el.Label; if (was != from) { log.WriteLine("  catalogue '{0}' ({1}): left as it is", lab, was); continue; }
            f.SetValue(el.Id, to); el.Label = lab.Replace(from, to); n++;
            log.WriteLine("  catalogue '{0}' ({1}) -> '{2}' ({3})", lab, was, el.Label, f.GetValue(el.Id));
        }
        return n;
    }
    // every pipe of one physical alternative whose material is exactly 'from'; parents first, so an inherited value is never made local
    public static int Pipes(IStormSewerModel m, int altId, string label, string from, string to, TextWriter log)
    {
        var dds = m.DomainDataSet; int pt = dds.DomainDataSetType().AlternativeType("Physical").Id; IField f = dds.FieldManager.AlternativeField("Physical_Material", pt, 3, altId);
        var ids = dds.DomainElementManager(3).ElementIDs().Cast<int>().ToList(); int n = 0;
        foreach (int id in ids) if (Convert.ToString(f.GetValue(id)) == from) { ((IEditField)f).SetValue(id, to); n++; }
        var c = ids.GroupBy(id => Convert.ToString(f.GetValue(id))).OrderByDescending(g => g.Count()).Select(g => (g.Key == "" ? "blank" : g.Key) + " " + g.Count().ToString(CultureInfo.InvariantCulture));
        log.WriteLine("  alternative {0} '{1}': {2} pipes changed; now {3}", altId, label, n, string.Join(", ", c));
        return ids.Count(id => Convert.ToString(f.GetValue(id)) == from);
    }
}
