# wombshine_ops

A simple operations app for Wombshine on top of ERPNext. It's a Frappe app, served at
`plan.wombshine.com/ops`; `ops.wombshine.com` redirects there.

Each job is one phone-friendly screen and one server call. That call creates **and submits** every ERPNext
document the job needs, as the signed-in person, in a single transaction. ERPNext stays the system of
record: stock ledger, batches and best-before, subcontracting. Every screen links to the same records in
ERPNext, and ERPNext's app switcher and user menu link back.

Design and decisions: `work/simple-operations-ui/` in the Wombshine workspace.

## Jobs

| Screen | ERPNext documents |
|---|---|
| A delivery arrived | Purchase Receipt; each batch's best-before set from shelf life or as entered; labels |
| We mixed powder | weigh-out sheet; one Manufacture entry (powders out of Stores, mix into Stores); label |
| Order truffles | subcontract Purchase Order + Subcontracting Order + powder sent (works out how much to post) |
| Truffles arrived | Subcontracting Receipt; labels |
| We packed boxes | one Manufacture entry: one to three truffle types per box of six, one Truffle Card per type, the box kit |
| After posting | Delivery Note to *Shopify Web Shop* + postal boxes used |
| Markets | *Off to a market* (move to Market Stall, for overnight festivals); *After a market*: Delivery Note to *Market Sales*, Material Issue for tasters and spoilage, the rest brought back |
| Count or throw away | Stock Reconciliation (differences only) / Material Issue |
| What do we need? | read only: what to buy, mix, order and pack |
| Recent and undo | cancels the person's own jobs from today, in reverse order |
| Print labels | `/ops_labels`: DYMO LabelWriter, Large Address (99012) labels |

Mixing and packing make no work order and leave nothing in Work In Progress.

## Guardrails

These are server-side and apply to everyone, in ERPNext's desk too; Administrator is exempt. They refuse:

- a warehouse with a customer;
- *Add to Transit* on Material Transfer;
- serial numbers on batch items;
- stock put in the wrong place, including Work In Progress outside a work order;
- expired batches on a Delivery Note.

New items with a name close to an existing one get a warning. A daily check emails `wombshine_ops_alerts`
(site config; default mark@wombshine.com) about drift, stuck Work In Progress and old drafts.

## Development

You need Docker and Node 20+. Everything runs against a local bench and never touches a live site.

```bash
docker compose -f dev/compose.yaml pull
dev/bench.sh up       # MariaDB, Redis, ERPNext v16.62 with this app mounted
dev/bench.sh init     # site "dev": Wombshine model (setup_wombshine.py) + opening stock + test users
dev/bench.sh test     # Python tests (run as an operator with full permissions, rolled back)
cd frontend && yarn && yarn test && yarn build && yarn e2e   # unit tests, build, phone-sized browser tests
```

The dev site is at http://localhost:8000. Sign in as `raine@example.com` / `dev-password-1`.

## Release

1. Tag `vX.Y.Z`.
2. Pin the tag in `infrastructure/erpnext/apps.json`.
3. Push to build the image.
4. Follow the Deployment Handbook's update runbook. The first time only, run `bench --site all install-app wombshine_ops` before `migrate`.

## Licence

MIT
