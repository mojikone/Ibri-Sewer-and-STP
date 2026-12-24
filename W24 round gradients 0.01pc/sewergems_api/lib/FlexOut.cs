using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using Haestad.Domain;
using Haestad.Support.Support;
using Haestad.Support.Units;
using OpenFlows.StormSewer.Domain;

// W23: field values as the SewerGEMS tables show them: the field's own label, the unit and decimals stored in the model file
public class FlexOut
{
    readonly IDomainDataSet dds; readonly int scen; readonly Dictionary<string, NumericFormatter> fmt = new Dictionary<string, NumericFormatter>();
    public FlexOut(IStormSewerModel m, int scenarioId, string stsw)
    {
        dds = m.DomainDataSet; scen = scenarioId; var t = dds.DomainDataSetType();
        var x = new System.Xml.XmlDocument(); x.Load(stsw);
        foreach (System.Xml.XmlElement e in x.GetElementsByTagName("NumericFormatter"))
        {
            NumericFormatter f = null; string n = e.GetAttribute("Name");
            try { f = t.NumericFormatter(n); } catch { }
            if (f == null) continue;
            f.DecimalDigits = int.Parse(e.GetAttribute("DecimalDigits")); f.FormatCode = e.GetAttribute("FormatCode");
            var du = Unit.FromSerializedString(e.GetAttribute("DisplayUnit")); if (du == null) throw new Exception("unknown unit " + e.GetAttribute("DisplayUnit")); f.DisplayUnit = du;
            fmt[n] = f;
        }
    }
    public int Formats { get { return fmt.Count; } }
    public NumericFormatter FormatOf(IField f)
    {
        var d = f as IDomainField; if (d == null || d.FieldType == null) return null;
        NumericFormatter r; string n = d.FieldType.NumericFormatterName; return n != null && fmt.TryGetValue(n, out r) ? r : null;
    }
    public string FormatName(IField f) { var d = f as IDomainField; return d == null || d.FieldType == null ? "" : d.FieldType.NumericFormatterName ?? ""; }
    public object Raw(IField f, int id)
    {
        var r = f as IResultTimeVariantField; return r != null ? r.GetValue(id, scen, 0) : f.GetValue(id);
    }
    public string Text(IField f, object v)
    {
        if (v == null || v is DBNull) return "";
        var u = f as IUnitizedField; var nf = FormatOf(f);
        if (v is double && u != null && nf != null) return double.IsNaN((double)v) ? "(N/A)" : nf.StringFromDoubleUnit((double)v, Unit.FromIndex(u.WorkingUnitIndex));
        return Convert.ToString(v, CultureInfo.InvariantCulture);
    }
    static string Q(string s) { return "\"" + (s ?? "").Replace("\"", "'").Replace("\n", " ").Replace("\r", "") + "\""; }
    // every input field of the element type (all alternatives), then the result fields the SewerGEMS table files name
    public IEnumerable<KeyValuePair<string, IField>> All(int type, string[] tableFiles)
    {
        var seen = new HashSet<string>(); var fm = dds.FieldManager;
        foreach (IAlternativeType at in dds.DomainDataSetType().AlternativeTypes())
        {
            FieldCollection c = null; try { c = fm.DomainElementFields(at.Id, type); } catch { }
            if (c != null) foreach (IField f in c) if (seen.Add(f.Name)) yield return new KeyValuePair<string, IField>("input:" + at.Name, f);
        }
        foreach (var file in tableFiles)
        {
            var x = new System.Xml.XmlDocument(); x.Load(file);
            foreach (System.Xml.XmlElement e in x.GetElementsByTagName("Field"))
            {
                string n = e.GetAttribute("Name"), eng = e.GetAttribute("Descriptor1"), rr = e.GetAttribute("Descriptor2"); IField f = null;
                if (e.GetAttribute("Type") != "ResultField" || seen.Contains(n) || ((System.Xml.XmlElement)e.ParentNode).GetAttribute("DomainElementTypeID") != type.ToString()) continue;
                try { f = fm.ResultField(n, eng, rr); } catch { }
                if (f != null && seen.Add(n)) yield return new KeyValuePair<string, IField>(eng + ":" + rr, f);
            }
        }
        foreach (string eng in new[] { "DelawareProductEngine", "GravityDerivedEngine" })
            foreach (string rr in dds.DomainElementManager(type).DomainElementType().SupportedResultRecordTypeNames())
            {
                FieldCollection c = null; try { c = fm.ResultFields(eng, rr, type); } catch { }
                if (c != null) foreach (IField f in c) if (seen.Add(f.Name)) yield return new KeyValuePair<string, IField>(eng + ":" + rr, f);
            }
    }
    public void Probe(int type, IList<int> ids, string csv, string[] tableFiles, TextWriter log)
    {
        int n = 0;
        using (var w = new StreamWriter(csv, false, new UTF8Encoding(false)))
        {
            w.WriteLine("source,name,label,format,unit,working_unit," + string.Join(",", ids.Select(i => "raw_" + i + ",text_" + i)));
            foreach (var kv in All(type, tableFiles))
            {
                var f = kv.Value; var nf = FormatOf(f); var u = f as IUnitizedField; string wu = ""; try { if (u != null) wu = Unit.FromIndex(u.WorkingUnitIndex).Name; } catch (Exception ex) { wu = ex.GetType().Name; }
                var o = new List<string> { Q(kv.Key), Q(f.Name), Q(f.Label), Q(FormatName(f)), Q(nf == null ? "" : nf.ShortLabel), Q(wu) };
                foreach (int id in ids)
                {
                    try { var v = Raw(f, id); o.Add(Q(Convert.ToString(v, CultureInfo.InvariantCulture))); o.Add(Q(Text(f, v))); }
                    catch (Exception ex) { o.Add(Q("ERR " + ex.GetType().Name)); o.Add(Q(ex.Message)); }
                }
                w.WriteLine(string.Join(",", o)); n++;
            }
        }
        log.WriteLine("type {0}: {1} fields, {2} formats", type, n, fmt.Count);
    }

    // the diameter kept in the pipe record beside the catalogue size: set to the size's own inside diameter, one physical alternative at a time
    public static int FixDiameters(IStormSewerModel m, int altId, TextWriter log)
    {
        var dds = m.DomainDataSet; var fm = dds.FieldManager; int pt = dds.DomainDataSetType().AlternativeType("Physical").Id; var cat = SizeCheck.Catalogue(m);
        IField fs = fm.AlternativeField("CatalogPipeType_CatalogPipeSize", pt, 3, altId), fd = fm.AlternativeField("ConduitDiameter", pt, 3, altId), fl = fm.AlternativeField("Physical_ConduitShapeLabel", pt, 3, altId);
        IDictionary size = fs.GetValues(), dia = fd.GetValues(); int n = 0, none = 0; double worst = 0;
        foreach (int id in dds.DomainElementManager(3).ElementIDs())
        {
            string g = Convert.ToString(size.Contains(id) ? size[id] : fs.GetValue(id)).ToLowerInvariant().Trim('{', '}'); Tuple<string, double> c;
            if (!cat.TryGetValue(g, out c) && !cat.TryGetValue("{" + g + "}", out c)) { none++; continue; }
            double have = Convert.ToDouble(dia.Contains(id) ? dia[id] : fd.GetValue(id)) * 304.8; if (Math.Abs(have - c.Item2) <= 0.02) continue;
            ((IEditField)fd).SetValue(id, c.Item2 / 304.8); ((IEditField)fl).SetValue(id, "Circle - " + c.Item2.ToString("0.0", CultureInfo.InvariantCulture) + " mm"); n++; worst = Math.Max(worst, Math.Abs(have - c.Item2));
        }
        int left = 0; dia = fd.GetValues();
        foreach (DictionaryEntry e in dia) { Tuple<string, double> c; string g = Convert.ToString(fs.GetValue((int)e.Key)).ToLowerInvariant().Trim('{', '}'); if (cat.TryGetValue(g, out c) && Math.Abs(Convert.ToDouble(e.Value) * 304.8 - c.Item2) > 0.02) left++; }
        log.WriteLine("  alternative {0}: {1} diameters corrected (largest change {2:0.0} mm), {3} pipes without a catalogue size, {4} still different", altId, n, worst, none, left); return left;
    }

    // one row per active element: for each column (label=field[|engine|record], or field for an input) the value in the unit shown and the text shown
    public IField Find(string spec, int type)
    {
        var a = spec.Split('|'); var fm = dds.FieldManager; if (a.Length == 3) return fm.ResultField(a[0], a[1], a[2]);
        foreach (IAlternativeType at in dds.DomainDataSetType().AlternativeTypes()) { FieldCollection c = null; try { c = fm.DomainElementFields(at.Id, type); } catch { } if (c != null) foreach (IField f in c) if (f.Name == a[0]) return f; }
        return null;
    }
    public string Export(int type, IDictionary<int, string> labels, ICollection<int> ids, string[] specs, string csv)
    {
        var ci = CultureInfo.InvariantCulture; var hs = new HmIDCollection(ids.ToArray()); var F = specs.Select(x => Find(x, type)).ToArray(); var V = new List<IDictionary>(); var U = new List<Unit>(); var N = new List<NumericFormatter>(); int slow = 0;
        for (int k = 0; k < F.Length; k++)
        {
            if (F[k] == null) throw new Exception("no field " + specs[k]);
            IDictionary d = null; var r = F[k] as IResultTimeVariantField;
            try { d = r != null ? r.GetValuesForElementIDs(hs, scen, 0) : F[k].GetValues(hs); } catch { }
            int first = ids.First(); bool good = d != null && d.Count == ids.Count && Convert.ToString(d[first], ci) == Convert.ToString(Raw(F[k], first), ci);
            if (!good) { d = new Hashtable(); foreach (int id in ids) d[id] = Raw(F[k], id); slow++; }
            V.Add(d); var u = F[k] as IUnitizedField; U.Add(u == null ? null : Unit.FromIndex(u.WorkingUnitIndex)); N.Add(FormatOf(F[k]));
        }
        using (var w = new StreamWriter(csv, false, new UTF8Encoding(false)))
        {
            w.WriteLine("id\tlabel\t" + string.Join("\t", F.Select((f, k) => { var nf = U[k] == null ? null : N[k]; string h = f.Label + "~" + (nf == null ? "" : nf.DisplayUnit.Label) + "~" + (nf == null ? "" : nf.DecimalDigits.ToString(ci)); return h + "~value\t" + h + "~shown"; })));
            foreach (int id in ids)
            {
                var o = new List<string> { id.ToString(ci), labels[id] };
                for (int k = 0; k < F.Length; k++)
                {
                    object v = V[k][id]; string num = "", txt;
                    if (v is double && U[k] != null && N[k] != null && !double.IsNaN((double)v)) { num = N[k].DoubleFromDoubleUnit((double)v, U[k]).ToString("R", ci); txt = N[k].StringFromDoubleUnit((double)v, U[k]); }
                    else if (v is int && (F[k].Name == "HMITopologyStartNodeID" || F[k].Name == "HMITopologyStopNodeID")) txt = labels[(int)v];
                    else txt = Text(F[k], v);
                    o.Add(num); o.Add(txt);
                }
                w.WriteLine(string.Join("\t", o));
            }
        }
        return ids.Count + " rows, " + F.Length + " columns (" + slow + " read one by one)";
    }

    const string G = "|GravityDerivedEngine|", D = "|DelawareProductEngine|";
    static readonly string[] Pipe = { "HMITopologyStartNodeID", "HMITopologyStopNodeID", "DerivedConduitSizeResults_CatalogPipeSize" + G + "DerivedConduitSizeResults", "ConduitDiameter", "Physical_DarcyWeisbachE", "Physical_UserDefinedLength",
        "GravityDerivedConduitResults_StartGroundElevation" + G + "GravityDerivedConduitResults", "GravityDerivedConduitResults_StopGroundElevation" + G + "GravityDerivedConduitResults", "Physical_UpstreamInvert", "Physical_DownstreamInvert",
        "DerivedLinkResults_Slope" + G + "DerivedLinkResults", "GravityDerivedConduitResults_StartCover" + G + "GravityDerivedConduitResults", "GravityDerivedConduitResults_StopCover" + G + "GravityDerivedConduitResults",
        "BasicFlowResults_Flow" + D + "BasicFlowResults", "BasicVelocityResults_Velocity" + D + "BasicVelocityResults", "GVFConduitResults_NormalDepth" + D + "GVFConduitResults", "GVFConduitResults_NormalDepthOverRise" + D + "GVFConduitResults",
        "StandardLinkDepthResults_StandardLinkDepthRiseRatio" + D + "StandardLinkDepthResults", "GravityDerivedCapacityResults_FullFlowCapacity" + G + "GravityDerivedCapacityResults", "GravityDerivedCapacityResults_DesignCapacity" + G + "GravityDerivedCapacityResults",
        "GravityDerivedCapacityResults_FlowToDesignCapacityRatio" + G + "GravityDerivedCapacityResults", "GVFTractiveStressResults_CalculatedTractiveStress" + D + "GVFTractiveStressResults" };
    static readonly string[] Hole = { "HMIGeometryXCoordinate", "HMIGeometryYCoordinate", "Physical_GroundElevation", "Physical_RimElevation", "Physical_InvertElevation", "DerivedNodeResults_StructureDepth" + G + "DerivedNodeResults", "SanitaryFlowResults_SanitaryBaseLoad" + D + "SanitaryFlowResults",
        "FlowInResults_TotalFlowIn" + D + "FlowInResults", "FlowOutResults_TotalFlowOut" + D + "FlowOutResults", "BoundingDepthResults_DepthOut" + D + "BoundingDepthResults",
        "BoundingHydraulicGradeResults_HydraulicGradeLineIn" + D + "BoundingHydraulicGradeResults", "BoundingHydraulicGradeResults_HydraulicGradeLineOut" + D + "BoundingHydraulicGradeResults" };
    static readonly string[] Out = { "HMIGeometryXCoordinate", "HMIGeometryYCoordinate", "Physical_GroundElevation", "Physical_InvertElevation", "FlowOutResults_TotalFlowOut" + D + "FlowOutResults",
        "BasicHydraulicGradeResults_HydraulicGrade" + D + "BasicHydraulicGradeResults", "BasicDepthResults_Depth" + D + "BasicDepthResults" };
    // W24: the sewers laid out but not designed (switched off, the reason in their notes), with the input values SewerGEMS shows
    public static void ExportNotDesigned(IStormSewerModel m, string stsw, string dir, TextWriter log)
    {
        var labels = new Dictionary<int, string>(); var x = new FlexOut(m, m.ActiveScenario.Id, stsw); var pipes = new List<int>(); var holes = new List<int>(); var note = new List<string>();
        foreach (var c in m.Network.Conduits.Elements()) { labels[c.Id] = c.Label; if (!c.Input.IsActive && (c.Notes ?? "").StartsWith(W23R2.Reason)) pipes.Add(c.Id); }
        foreach (var h in m.Network.Manholes.Elements()) { labels[h.Id] = h.Label; if (!h.Input.IsActive && (h.Notes ?? "").StartsWith(W23R2.Reason)) holes.Add(h.Id); }
        foreach (var o in m.Network.Outfalls.Elements()) labels[o.Id] = o.Label;
        log.WriteLine("  not designed: conduits {0}; manholes {1}", x.Export(3, labels, pipes, new[] { "HMITopologyStartNodeID", "HMITopologyStopNodeID", "HMIGeometryScaledLength" }, Path.Combine(dir, "not_designed_conduits.tsv")),
            x.Export(1, labels, holes, new[] { "HMIGeometryXCoordinate", "HMIGeometryYCoordinate", "Physical_GroundElevation" }, Path.Combine(dir, "not_designed_manholes.tsv")));
    }
    public static void ExportScenario(IStormSewerModel m, string stsw, string scenario, string dir, TextWriter log)
    {
        var t = DateTime.Now; int sid = 0; foreach (IModelingElement e in m.DomainDataSet.ScenarioManager.Elements()) if (e.Label == scenario) sid = e.Id;
        if (sid == 0) throw new Exception("no scenario " + scenario); m.SetActiveScenario(m.Scenarios.Element(sid)); if (!m.Scenarios.Element(sid).HasResults) throw new Exception("no results: " + scenario);
        var labels = new Dictionary<int, string>(); var x = new FlexOut(m, sid, stsw);
        var pipes = new List<int>(); foreach (var c in m.Network.Conduits.Elements()) { labels[c.Id] = c.Label; if (c.Input.IsActive) pipes.Add(c.Id); }
        var holes = new List<int>(); foreach (var h in m.Network.Manholes.Elements()) { labels[h.Id] = h.Label; if (h.Input.IsActive) holes.Add(h.Id); }
        var ends = new List<int>(); foreach (var o in m.Network.Outfalls.Elements()) { labels[o.Id] = o.Label; if (o.Input.IsActive) ends.Add(o.Id); }
        string f = Path.Combine(dir, scenario.Replace(" ", "_"));
        log.WriteLine("  {0}: conduits {1}; manholes {2}; outfalls {3}; {4:0} s", scenario, x.Export(3, labels, pipes, Pipe, f + "_conduits.tsv"), x.Export(1, labels, holes, Hole, f + "_manholes.tsv"), x.Export(5, labels, ends, Out, f + "_outfalls.tsv"), (DateTime.Now - t).TotalSeconds);
    }

    /// the display setting of the load typed in at a manhole (Sanitary Loads collection), and the text of its first loads in the active scenario
    public string LoadInput(ICollection<int> ids, int howMany)
    {
        var f = Find("SanitaryLoads", 1); var o = new List<string>(); int n = 0;
        foreach (int id in ids)
        {
            var clm = Raw(f, id) as ICollectionFieldListManager; if (clm == null) continue; var q = clm.Field("SanitaryPatternLoadType_SanitaryBaseFlow"); var nf = FormatOf(q);
            if (n == 0) o.Add("setting '" + FormatName(q) + "', " + nf.DisplayUnit.Label + ", " + nf.DecimalDigits + " decimals");
            foreach (DictionaryEntry e in q.GetValues()) { if (e.Value is double) o.Add(id + ": " + Text(q, e.Value)); }
            if (++n >= howMany) break;
        }
        return string.Join("; ", o);
    }
}
