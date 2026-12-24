using System;
using System.IO;
using System.Linq;
using Haestad.Domain;
using Haestad.Support.Support;
using OpenFlows.StormSewer.Domain;

// W22: conduits created by W22Build carry no infiltration (job 095: the model 12.7 m3/d below the design at the plant).
// Every active gravity conduit without it (lift stubs '-ST' excepted) gets the model's own rule from alternative
// InfiltrationAndInflow of the scenario: load type 1, rate per loading unit and loading unit copied from a conduit that has it.
public static class W22Infil
{
    public static int Apply(IStormSewerModel m, int scenarioId, TextWriter log)
    {
        var dds = m.DomainDataSet; var fm = dds.FieldManager;
        int at = dds.DomainDataSetType().AlternativeType("InfiltrationAndInflow").Id;
        int alt = dds.ScenarioManager.Elements().Cast<IScenario>().First(x => x.Id == scenarioId).AlternativeID("InfiltrationAndInflow");
        var fType = (IEditField)fm.AlternativeField("InfiltrationLoadType", at, 3, alt);
        var fRate = (IEditField)fm.AlternativeField("InfiltrationRatePerLoadingUnit", at, 3, alt);
        var fUnit = (IEditField)fm.AlternativeField("InfiltrationLoadingUnit", at, 3, alt);
        var cs = m.Network.Conduits.Elements().Where(c => c.Input.IsActive).ToList();
        var src = cs.First(c => Convert.ToInt32(fType.GetValue(c.Id)) == 1);
        object t = fType.GetValue(src.Id), r = fRate.GetValue(src.Id), u = fUnit.GetValue(src.Id);
        int n = 0;
        foreach (var c in cs)
        {
            if (c.Label.EndsWith("-ST") || Convert.ToInt32(fType.GetValue(c.Id)) == 1) continue;
            fType.SetValue(c.Id, t); fRate.SetValue(c.Id, r); fUnit.SetValue(c.Id, u); n++;
        }
        log.WriteLine("  infiltration set on {0} conduits (alternative {1}; type {2}, rate {3}, unit {4}, from {5})", n, alt, t, r, u, src.Label);
        return n;
    }
}
