# Profile activity dashboard

The dark and light SVGs are generated locally with Python's standard library. No personal access token, secrets or external stats service is required. The only remote data source is the public aggregate calendar at https://github.com/users/ForgeAndFangStudio/contributions.

GitHub does not document that HTML endpoint as a stable API, so the parser validates all cells, tooltip counts and date coverage before writing images. If the page structure changes or access fails, the workflow fails and preserves existing committed cards. The card reports the source calendar's last date, not an artificial real-time claim.

Run manually:

    python3 -m unittest discover -s tests
    python3 tools/dashboard.py

The workflow runs daily and can also be dispatched manually. It grants only contents-write access to this repository's built-in token, uses an immutable official checkout action revision, and stages only the two dashboard images. If repository inactivity disables the schedule, re-enable the new workflow and dispatch it manually.

The old 3D wall, metrics and snake workflows and assets are retained as historical references, outside the executable workflows directory. They are not current dashboard data and must not be run without security review. The existing METRICS_TOKEN is no longer referenced by active workflows; if it is dedicated to these old workflows, the owner may revoke it independently.
