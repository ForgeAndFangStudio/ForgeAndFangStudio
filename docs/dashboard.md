# Classic Forge & Fang visual dashboard

The original cyberpunk profile layout is preserved. The animated typing header, badges, tech icons, 3D contribution wall, Live Intel metrics, language chart, achievement indicators, advanced metrics, milestones, Neural Pulse and contribution snake are present in their original order. The obsolete public API stats services (including endpoints returning 402 or 503 when tested) have been replaced with locally generated SVGs. The typing and badge images still request public profile information only, never a credential.

The light/dark wall and matrix, local stats and graph widgets are generated with Python's standard library. No personal access token, user-configured secrets or external stats service is required. The workflow uses GitHub's built-in repository token for rate-limited public REST GET requests to the account and its public repository language metadata only; endpoint allowlisting and redirect rejection prevent forwarding this token to other hosts. Calendar history is fetched without credentials. Data sources: the public aggregate calendar at https://github.com/users/ForgeAndFangStudio/contributions (one complete calendar year per request, validated and clipped to actual account creation date from the public user API through the current UTC date) and GitHub's public API for language bytes of the user's public non-fork owned repositories. Private activity contributes only the daily aggregate GitHub exposes; private repository names, code and language mix are not accessed. Achievement indicators are computed from actual contributions, not third-party trophy ranks. The animation traverses real calendar cells rather than simulating additional activity.

GitHub does not document the public calendar HTML endpoint as a stable API, so the parser validates each full calendar year, tooltip counts, leap-day coverage and every day from account creation through the current UTC date before writing. A failed fetch or unexpected format fails closed, preserving existing committed cards. The headline, streak, 3D wall, advanced matrix and snake cover the entire verified account history; the Neural Pulse intentionally shows only the last 30 days. Year panels include all dates in their observed ranges, with one shared height scale for the 3D wall. Card timestamps use the latest validated calendar date.

Run manually:

    python3 -m unittest discover -s tests
    python3 tools/dashboard.py

The workflow runs daily and can be dispatched manually. It grants only contents-write access to this repository's built-in token, uses an immutable official checkout action revision, and stages only the twelve generated dashboard images. If repository inactivity disables the schedule, re-enable the new workflow and dispatch manually.

Old 3D wall, metrics and snake workflows and historical assets remain archived, outside the executable workflows directory. They are not current dashboard data and must not be run without security review. The existing METRICS_TOKEN is no longer referenced by active workflows; if dedicated to these old workflows, the owner may revoke it independently.
