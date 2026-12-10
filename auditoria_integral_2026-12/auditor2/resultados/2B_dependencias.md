# Dependencias (2B) — 10/12/2026
- pip-audit 2.10.1, servicio PyPI (base de avisos PyPA/OSV publicada en PyPI), `--no-deps --disable-pip`:
  - requirements-bloqueado.txt: 31 paquetes, 0 avisos conocidos (2B_pip_audit_bloqueado_pypi.json).
  - requirements.txt: 3 paquetes, 0 avisos conocidos (2B_pip_audit_requirements_pypi.json).
- Servicio OSV (api.osv.dev): NO consultado; el proxy de esta sesión rechaza ese host (403). Sin verificar por OSV.
- Sin hashes en los requirements (pip-audit lo advierte): la instalación no comprueba integridad por hash.
