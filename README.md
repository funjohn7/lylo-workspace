# Lylo Workspace

Lylo Ops workspace for trip management, driver coordination, route planning, and daily transport operations.

## Work to Home

Plan routes for one or more drivers, preview and copy map snapshots, and prepare WhatsApp route drafts. The [GitHub Pages site](https://funjohn7.github.io/lylo-workspace/) serves the complete Work to Home interface. Start the local Python backend before using real trip features.

## Connect the GitHub Pages site

On the same computer as the running backend, open GitHub Pages in Chrome, choose **Connect local workspace**, and authorize the connection on the local page. Allow Chrome's loopback access prompt if it appears. The authorization expires after eight hours or a service restart. Operational data and credentials stay on the local machine. The original local website also remains available.

## Run locally

Use Python, Node.js, and Google Chrome. WhatsApp draft handoff uses the macOS app.

```sh
python3 -m venv lylo-autoentry/.venv
lylo-autoentry/.venv/bin/python -m pip install -r lylo-autoentry/requirements.txt
cd work-home-dispatch
npm ci
npm run build
../lylo-autoentry/.venv/bin/python run.py
```

Open [Work to Home](http://127.0.0.1:8767/). Before connecting to live Morpheus, configure `MORPHEUS_PROJECT_ID`, `MORPHEUS_ORGANIZATION_ID`, and `MORPHEUS_SERVICE_PREFIX` in your local environment. Run `../lylo-autoentry/.venv/bin/python run.py --authorize morpheus` to sign in with an authorized account. See [operation notes](work-home-dispatch/README.md).

## Data examples

- [Sample trips](examples/sample_trips.csv) contains fictional records for reference.
- [Aggregate snapshot](examples/aggregate_snapshot.json) contains counts from one loaded historical window. It describes the trips shown in the workspace, so it is not a full Morpheus booking count.

Operational databases and browser sessions are kept in the internal environment.

## Tests

From the repository root:

```sh
node --check work-home-dispatch/static/app.js
PYTHONPATH=work-home-dispatch:lylo-autoentry lylo-autoentry/.venv/bin/python -m unittest discover -s work-home-dispatch/tests -q
```
