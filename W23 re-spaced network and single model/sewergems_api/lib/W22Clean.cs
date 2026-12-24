using System;
using System.IO;
using System.Linq;
using System.Collections;
using System.Collections.Generic;
using Haestad.Domain;
using Haestad.Support.Support;
using OpenFlows.StormSewer.Domain;

// W22 clean-up of the SC1-2056 model so a run reports only real departures (register M19):
// 1. the design alternative's slope-versus-size table: the maximum slope of every size 4 % (it was the Table 11 minimum
//    + 0.0001 %, which flagged every steepened or ground-following pipe); the minimum (Table 11) kept;
// 2. the 1 m lift stubs laid at 1 % (they were 0.2 %, under Table 11); their outfall invert follows;
// 3. unit-load rows with zero units removed from the design and check years' sanitary alternatives.
public static class W22Clean
{
    public static void Run(IStormSewerModel m, int scenarioId, IList<int> sanitaryAlts, TextWriter log)
    {
        var dds = m.DomainDataSet; var dst = dds.DomainDataSetType(); var fm = dds.FieldManager;
        var s = dds.ScenarioManager.Elements().Cast<IScenario>().First(x => x.Id == scenarioId);
        var at = dst.AlternativeType("Design"); int alt = s.AlternativeID("Design"); var am = dds.AlternativeManager(at.Id);
        var f = (IEditField)am.SystemRecordField("SystemSlopeVersusRiseTable");
        var lm = f.GetValue(alt); var clm = (ICollectionFieldListManager)lm;
        var dv = (System.Data.DataView)lm.GetType().GetProperty("DataView").GetValue(lm, null);
        int n = 0;
        foreach (var item in dv.Cast<System.Data.DataRowView>().Select(r => Convert.ToInt32(r["ItemID"])).ToList())
        { ((IEditField)clm.Field("SystemSlopeVersusRiseTable_MaximumSlope")).SetValue(item, 0.04); n++; }
        f.SetValue(alt, lm);
        log.WriteLine("  design alternative {0}: maximum slope 4 % on {1} sizes", alt, n);

        n = 0;
        foreach (var c in m.Network.Conduits.Elements().Where(c => c.Input.IsActive && c.Label.EndsWith("-ST")))
        {
            var i = c.Input; i.StopInvert = i.StartInvert - 0.01;
            var o = i.StopNode as OpenFlows.StormSewer.Domain.ModelingElements.NetworkElements.IOutfall;
            if (o != null) o.Input.InvertElevation = i.StopInvert;
            n++;
        }
        log.WriteLine("  lift stubs laid at 1 %: {0}", n);

        int sat = dst.AlternativeType("SanitaryLoading").Id;
        foreach (int sa in sanitaryAlts)
        {
            var col = (IEditField)fm.AlternativeField("SanitaryLoads", sat, 1, sa);
            int removed = 0, failed = 0; string how = null;
            foreach (var h in m.Network.Manholes.Elements())
            {
                object l2; try { l2 = col.GetValue(h.Id); } catch { continue; }
                if (l2 == null) continue;
                var dv2 = (System.Data.DataView)l2.GetType().GetProperty("DataView").GetValue(l2, null);
                var zero = dv2.Cast<System.Data.DataRowView>().Where(r => Convert.ToInt32(r["LoadDefinition"]) == 1 &&
                    (r["SanitaryUnitLoadType_LoadingUnitNumber"] == DBNull.Value || Convert.ToDouble(r["SanitaryUnitLoadType_LoadingUnitNumber"]) == 0.0))
                    .Select(r => Convert.ToInt32(r["ItemID"])).ToList();
                if (zero.Count == 0) continue;
                var mi = l2.GetType().GetMethods().FirstOrDefault(x => (x.Name == "Remove" || x.Name == "Delete") && x.GetParameters().Length == 1 && x.GetParameters()[0].ParameterType == typeof(int));
                if (mi == null) { failed += zero.Count; continue; }
                how = mi.Name;
                foreach (var z in zero) { try { mi.Invoke(l2, new object[] { z }); removed++; } catch { failed++; } }
                col.SetValue(h.Id, l2);
            }
            log.WriteLine("  sanitary alternative {0}: zero-unit rows removed {1} (method {2}), not removed {3}", sa, removed, how ?? "none", failed);
        }
    }
}
