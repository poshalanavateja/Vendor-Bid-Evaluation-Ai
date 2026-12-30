# Full app deployment

The `render.yaml` Blueprint defines two separate free Render services:

- **Static site:** React/Vite frontend with a Render `onrender.com` URL.
- **Web service:** FastAPI backend with a separate Render `onrender.com` URL.

The backend uses a separate **Neon Postgres** database for projects, original
documents, evaluations, and reports. It uses a **Groq** hosted open model for
inference. Local development still defaults to Ollama and SQLite.

## Accounts and secrets

1. Create or connect a Render account with access to this GitHub repository.
2. Create a Neon project and copy its Postgres connection string.
3. Create a Groq API key and check the model limits in the Groq console.
4. In Render, deploy the repository as a Blueprint using `render.yaml`. Enter
   `DATABASE_URL` and `GROQ_API_KEY` when Render prompts for secret values.
   Keep them out of GitHub and the frontend build variables.
5. Render assigns final service URLs during Blueprint planning. Set the API
   service's `FRONTEND_ORIGIN` to the static site URL and the static site's
   `VITE_API_BASE` to the API URL before approving the first deployment.

The frontend uses `/projects` as its home route, so the Blueprint rewrites
client-side routes to `index.html`. The API runs with one worker because active
evaluation state is in that process. Postgres keeps completed results and
original documents across restarts. In hosted mode, RAG uses lexical evidence
retrieval because the local Ollama embedding endpoint is unavailable.

## Move existing local reviews

The local `.bidpilot/reviews.sqlite3` file is intentionally excluded from Git.
After Neon is ready, run this from the repository root with `DATABASE_URL` set
in your shell environment:

```bash
python -m scripts.migrate_sqlite_to_postgres
```

The migration preserves project IDs, review IDs, original documents, vendor
scores, and generated reports. It can be rerun without making duplicate rows.
Do not put the database URL in a committed file.

## Verify the deployed app

1. Open the API `/api/health` URL and the frontend `/projects` URL.
2. Create a project; upload one government PDF or TXT and several vendor files.
3. Wait for scoring; open Results, Comparison, and Report.
4. Restart the API service and confirm the review remains in Saved reviews.
5. Open the portfolio project card after its link is changed to the Render URL.

Render's free web service sleeps when idle, so the first request can take about
a minute. The frontend retries its initial project and review requests. Hosted
model free-tier quotas can limit how many large evaluations run per day. This
public demo currently has no user accounts: use public or synthetic documents,
and do not upload confidential bids until access control is added.
