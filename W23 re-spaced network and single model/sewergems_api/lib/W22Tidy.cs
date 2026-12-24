using System;
using System.IO;
using System.Linq;
using System.Collections;
using System.Collections.Generic;
using Haestad.Domain;
using Haestad.Support.Support;
using OpenFlows.StormSewer.Domain;

// W22: inventory (read-only) and tidy of a case model - scenarios, alternatives of every type, calculation options.
public static class W22Tidy
{
    public static readonly string[] Types = { "Physical", "ActiveTopology", "SanitaryLoading", "InfiltrationAndInflow", "Design",
        "SystemFlows", "BoundaryCondition", "InitialSettings", "Hydrology", "Output", "UserDataExtensions", "Headloss", "Operational",
        "Water Quality", "Inlet Capacity", "Capital Cost", "Energy Cost", "Constituent", "Infiltration", "Bioswale" };

    static IEnumerable<KeyValuePair<string, int>> AltTypes(IDomainDataSet dds)
    {
        var dst = dds.DomainDataSetType();
        foreach (var n in Types) { int id = -1; try { id = dst.AlternativeType(n).Id; } catch { } if (id >= 0) yield return new KeyValuePair<string, int>(n, id); }
    }

    public static void Inventory(IStormSewerModel m, TextWriter log)
    {
        var dds = m.DomainDataSet; var sm = dds.ScenarioManager;
        var at = AltTypes(dds).ToList();
        log.WriteLine("== scenarios");
        foreach (IScenario s in sm.Elements())
            log.WriteLine("  {0} '{1}' parent {2} | {3} | calc {4}", s.Id, s.Label, s.ParentID,
                string.Join(" ", at.Select(t => { try { return t.Key + "=" + s.AlternativeID(t.Value); } catch { return t.Key + "=?"; } })),
                s.CalculationOptionsID("DelawareProductEngine"));
        foreach (var t in at)
        {
            var am = dds.AlternativeManager(t.Value);
            log.WriteLine("== alternatives {0}", t.Key);
            foreach (IAlternative a in am.Elements()) log.WriteLine("  {0} '{1}' parent {2} used by {3}", a.Id, a.Label, a.ParentID, a.ReferencedScenarios().Count);
        }
        log.WriteLine("== calculation options (DelawareProductEngine)");
        foreach (var e in sm.CalculationOptionsManager("DelawareProductEngine").Elements()) log.WriteLine("  {0} '{1}'", e.Id, e.Label);
    }

    // keep the listed scenarios and their ancestors; delete every other scenario (leaves first), then every alternative and
    // calculation option no remaining scenario uses (leaves first). A base alternative is deleted only when another base one remains.
    public static void Tidy(IStormSewerModel m, IList<int> keep, TextWriter log) { Tidy(m, keep, new List<int>(), log); }
    public static void Tidy(IStormSewerModel m, IList<int> keep, IList<int> keepCalc, TextWriter log)   // W23: calculation options kept though unused
    {
        var dds = m.DomainDataSet; var sm = dds.ScenarioManager;
        var keepAll = new HashSet<int>();
        foreach (int k in keep) for (int c = k; c != 0; c = ((IScenario)sm.Element(c)).ParentID) keepAll.Add(c);
        sm.ActiveScenarioID = keep[0];
        var victims = sm.Elements().Cast<IScenario>().Where(s => !keepAll.Contains(s.Id)).ToList();
        int guard = 0;
        while (victims.Count > 0 && guard++ < 5000)
        {
            var leaf = victims.FirstOrDefault(s => s.Children().Count == 0);
            if (leaf == null) { log.WriteLine("  STOPPED: scenarios with children left"); break; }
            log.WriteLine("  deleted scenario {0} '{1}'", leaf.Id, leaf.Label); sm.Delete(leaf.Id); victims.Remove(leaf);
        }
        foreach (var t in AltTypes(dds))
        {
            var am = dds.AlternativeManager(t.Value); bool again = true; int n = 0;
            while (again)
            {
                again = false;
                foreach (IAlternative a in am.Elements().Cast<IAlternative>().ToList())
                {
                    if (a.Children().Count > 0 || a.ReferencedScenarios().Count > 0) continue;
                    if (a.ParentID == 0 && am.Elements().Cast<IAlternative>().Count(x => x.ParentID == 0) < 2) continue;
                    try { am.Delete(a.Id); n++; again = true; } catch (Exception ex) { log.WriteLine("  could not delete {0} {1}: {2}", t.Key, a.Id, ex.Message); }
                }
            }
            log.WriteLine("  {0}: {1} unused alternatives deleted", t.Key, n);
        }
        var com = sm.CalculationOptionsManager("DelawareProductEngine");
        var used = new HashSet<int>(sm.Elements().Cast<IScenario>().Select(s => s.CalculationOptionsID("DelawareProductEngine")));
        foreach (var e in com.Elements().Cast<IModelingElement>().ToList())
            if (!used.Contains(e.Id) && !keepCalc.Contains(e.Id)) { try { com.Delete(e.Id); log.WriteLine("  deleted calc options {0} '{1}'", e.Id, e.Label); } catch (Exception ex) { log.WriteLine("  calc {0}: {1}", e.Id, ex.Message); } }
    }
}
