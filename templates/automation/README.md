# Automation Template (Docker + n8n + Supabase)

## Architecture Overview
- **Containers (`docker-compose.yml`)**: Unprivileged containers, explicit healthchecks, internal network isolation.
- **Workflow Automation (`workflows/`)**: Sanitized n8n workflows with English node titles and error handling.
- **Database (`supabase/migrations/`)**: PostgreSQL migrations with mandatory Row Level Security (RLS).

## Getting Started
1. Consult:
   - [standards/DOCKER.md](../../standards/DOCKER.md)
   - [standards/N8N.md](../../standards/N8N.md)
   - [standards/SUPABASE.md](../../standards/SUPABASE.md)
2. Ensure `config/project-profile.json` has `profiles: ["docker", "n8n", "supabase"]`.
3. Run `python3 scripts/validate_n8n.py` and `python3 scripts/security_check.py`.
