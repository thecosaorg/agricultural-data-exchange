# Living income • draft data contract

Reference: [DIASCA Farmer Actual & Living Income Guidance, second edition, July 2025](https://www.sustainable-supply-chains.org/fileadmin/INA/diasca/DIASCA/DIASCA_Farmer_Actual_and_Living_Income_Guidance_July_2025v2.pdf), sections on net household income, costs and the individual household gap. These are invented figures, including the benchmark. The provenance labels illustrate how data would be recorded.

[Input](input.json) represents one household and farm for one calendar year. Each field has a unit and a provenance label. Observed means directly reported, estimated means derived and proxy means a substitute. A null value means unknown, never zero. A missing required income component prevents a complete total. A reported zero contributes zero.

[Output](output.json) illustrates the manual reconciliation for this example. Sales of 4,000 less paid production costs of 1,000 plus 500 in other net farm income and zero off-farm income give USD 3,500. Assume no other transfers or in-kind income. Production costs measure resources used to produce the crop. Household income includes all applicable net income sources. Keep unpaid family labor as a separate opportunity cost, without deducting it again from household receipts. A missing labor valuation remains unknown.

Gap = net household income minus the applicable benchmark. Here 3,500 minus 4,200 gives −700 USD per household per year. Negative means shortfall. No engine or policy decision is implemented. The Python protocol is a draft interface for an already aggregated record.

## Decisions for Pavel

- Which country, crop, period, dataset and reporting currency apply? Which sources supplement missing costs and household income in Ethiopia Kobo?
- Which regional benchmark and price date apply? How should household size, inflation and currency be adjusted?
- How should self-consumption, mixed crops and shared costs be valued and apportioned without double counting?
- Can a protected household token link people to multiple farm Sites via relationships? Should an aggregate result be a claim with restricted evidence? Who may consent, access, retain and disclose each field?
