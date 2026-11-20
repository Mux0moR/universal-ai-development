# Full Stack Template (Python FastAPI + TypeScript React)

## Architecture Overview
- **Backend (`backend/`)**: FastAPI, Pydantic v2, Ruff, Mypy strict, Pytest.
- **Frontend (`frontend/`)**: React, Vite, TypeScript strict, ESLint, Prettier.
- **Localization**: Centralized in `locales/` (en, de, fr, fi, ru, ka, el - default: en).

## Getting Started
1. Consult:
   - [standards/PYTHON.md](../../standards/PYTHON.md)
   - [standards/TYPESCRIPT.md](../../standards/TYPESCRIPT.md)
2. Ensure `config/project-profile.json` has `profiles: ["python", "typescript"]`.
3. Run `python3 scripts/validate_project.py` before committing.
