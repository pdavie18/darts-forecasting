# Demonstration release gate

Local preview with demo/index.html or the standalone Oche.html. To rebuild the single file run python3 scripts/inline.py and use scripts/guide.html. For the original pinned research release only, regenerate the display data with python3 scripts/export_demo.py /path/to/authorised/DartsResearch from the repository root and review the diff. The exporter reads archived forecasts, aggregate scores, audited conditional laws and saved traces. It never runs the simulator.

The approved deployment unit would be the four files under demo/ alone. Use an existing HTTPS host behind an authenticated gateway with a named viewer allowlist. The sample Nginx location in configs/static.conf denies access until the administrator applies an approved authentication policy. Block direct origin access and directory listing. Test unauthenticated denial before inviting anyone. No analytics or external assets.

The standalone page is 3,392,513 bytes, about 952 KB with gzip. The largest asset is the saved distribution data. Enable gzip and replace assets together. Verify mobile navigation after each release. Roll back by restoring the preceding four-file build.

The GitHub CLI reported authentication. No new remote, private repository, hosting account or authorised audience was selected. A private Git repository alone does not ensure private web access. No external deployment, push, paid service or invitation is authorised. Approve the private GitHub target separately from the hosting destination, viewer list and rights to the selected derived exports.
