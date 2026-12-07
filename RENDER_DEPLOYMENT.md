# Deploying to Render

This guide covers deploying the Fair Scoring Site to Render as a brand-new site. It has one
**web service** built from `Dockerfile.prod`, one **Render PostgreSQL** database, and email sent
over SMTP through **Resend**. There is no `render.yaml` in this repository. You create the
services in the Render dashboard.

## Architecture

- **Web service (Docker).** The image runs `start_production.sh`, which runs
  `python manage.py migrate --noinput` and then starts gunicorn with `gunicorn.conf.py`. Gunicorn
  serves the Django app at `fair_scoring_site.wsgi:application`. The process runs as a non-root
  user.
- **Static files.** `collectstatic` runs when the image is built, and WhiteNoise serves the
  result from the image. Nothing needs to run at container start for static files.
- **Database.** A Render PostgreSQL 17 instance, reached through its Internal Database URL in
  `DATABASE_URL`.
- **Email.** Django sends mail through SMTP to `smtp.resend.com`.
- **Not in the deployment.** There is no background worker, and no media storage. The app has no
  file fields that store uploads. The CSV and TSV upload forms read the file and process it
  without saving it.

The site runs as one web instance. See [Run a single instance](#run-a-single-instance).

## Prerequisites

1. A Render account.
2. Access to the GitHub repository, connected to Render so Render can build from it.
3. A domain you can add DNS records to. Resend needs DNS records on the domain you send mail from.
   A custom domain for the site is optional, but the Resend domain is required.

## Resend setup

Resend sends the site's email. Set this up before the first deploy so the test email works on the
first try.

1. In Resend, add your sending domain. Resend shows DNS records for it. Add those records at your
   DNS provider, then wait until Resend marks the domain as verified.
2. Create an API key that has permission to send email. Copy the key when Resend shows it.
3. Use these SMTP values. They become environment variables in the next section.

   | Setting | Value |
   |---|---|
   | `EMAIL_HOST` | `smtp.resend.com` |
   | `EMAIL_PORT` | `587` (the default) |
   | `EMAIL_USE_TLS` | `true` (the default), which uses STARTTLS on port 587 |
   | `EMAIL_HOST_USER` | `resend` |
   | `EMAIL_HOST_PASSWORD` | the API key from step 2 |
   | `DEFAULT_FROM_EMAIL` | an address on the verified domain, such as `noreply@yourdomain.com` |

   To use implicit TLS on port 465 instead, set `EMAIL_PORT=465`, `EMAIL_USE_SSL=true`, and
   `EMAIL_USE_TLS=false`. Set only one of `EMAIL_USE_TLS` and `EMAIL_USE_SSL` to `true`.

`DEFAULT_FROM_EMAIL` must use the verified domain. Mail from any other domain is rejected or
ends up in spam, depending on Resend's checks.

## Environment variables

Set the variables once, in an **Environment Group**, and link that group to the web service. An
environment group is a Render feature for sharing variables across services. In the dashboard,
go to **Environment Groups**, choose **New Environment Group**, add the variables below, and save.

| Name | Required | Default | Purpose |
|---|---|---|---|
| `SECRET_KEY` | yes | none | Django secret key. Generate one with the command below. |
| `DATABASE_URL` | yes | none | The database's Internal Database URL. Whitespace is stripped. The app sets a 600-second connection lifetime and health checks. |
| `DEFAULT_FROM_EMAIL` | yes | none | From address for outgoing mail. It must be on the Resend-verified domain. |
| `EMAIL_HOST` | yes | none | SMTP host, `smtp.resend.com`. |
| `DEBUG` | no | `false` | Accepts `1`, `true`, `yes`, `on`, `0`, `false`, `no`, or `off`. Any other value stops startup. Leave it unset in production. |
| `ALLOWED_HOSTS` | no | empty | Comma-separated hostnames, such as your custom domain. |
| `CSRF_TRUSTED_ORIGINS` | no | empty | Comma-separated origins with the scheme, such as `https://scores.example.org`. |
| `RENDER_EXTERNAL_HOSTNAME` | no | none | Set by Render. The app adds it to `ALLOWED_HOSTS`, and adds `https://` plus the hostname to `CSRF_TRUSTED_ORIGINS`. Don't set it yourself. |
| `EMAIL_PORT` | no | `587` | SMTP port, as an integer. |
| `EMAIL_HOST_USER` | no | empty | `resend`. |
| `EMAIL_HOST_PASSWORD` | no | empty | The Resend API key. |
| `EMAIL_USE_TLS` | no | `true` | STARTTLS. Use with port 587. |
| `EMAIL_USE_SSL` | no | `false` | Implicit TLS. Use with port 465, and set `EMAIL_USE_TLS=false`. |
| `EMAIL_TIMEOUT` | no | `30` | SMTP timeout, in seconds. |
| `SERVER_EMAIL` | no | `DEFAULT_FROM_EMAIL` | From address for error emails sent to `ADMINS`. |
| `ADMINS` | no | empty | Who gets error emails, as `Name <a@example.com>,Other <b@example.com>`. Quote a name that contains a comma. An entry without an `@` stops startup. |
| `SECURE_HSTS_SECONDS` | no | `31536000` | HSTS `max-age`, in seconds. See [Custom domain](#custom-domain-optional) before you keep the default. |
| `DJANGO_LOG_LEVEL` | no | `INFO` | Log level for the `django` logger. |
| `PORT` | no | `8000` in the image | Port gunicorn binds to. Render sets it, so you don't set it yourself. |
| `GUNICORN_WORKERS` | no | `2` | Number of gunicorn worker processes. See [Instance size](#2-create-the-web-service). |
| `GUNICORN_TIMEOUT` | no | `120` | Seconds before gunicorn kills a silent worker. |
| `GUNICORN_MAX_REQUESTS` | no | `1000` | Requests a worker handles before gunicorn restarts it. This limits memory growth over time. |
| `GUNICORN_MAX_REQUESTS_JITTER` | no | `100` | Random extra requests added to `GUNICORN_MAX_REQUESTS`, so workers don't restart together. |

Generate `SECRET_KEY` on your machine with:

```bash
uv run python -c "import secrets; print(secrets.token_urlsafe(50))"
```

Changing `SECRET_KEY` later logs out every user and invalidates password reset links.

The app doesn't use the Django Sites framework, so there is no Site record to set. The password
reset and admin links use the hostname of the request.

## Render setup

### 1. Create the PostgreSQL database

1. In Render, choose **New**, then **PostgreSQL**.
2. Pick the same region as the web service. The Internal Database URL only resolves from services
   in the database's region.
3. Choose PostgreSQL 17. That matches the local Compose file and CI.
4. Choose a paid plan. Free database instances are for trying things out, not for a live site.
5. After the database is created, copy its **Internal Database URL**. Put it in the environment
   group as `DATABASE_URL`.

The **External Database URL** is for connecting from outside Render, such as running `psql` or
`pg_dump` from your laptop. The app doesn't use it.

### 2. Create the environment group

1. Go to **Environment Groups**, then **New Environment Group**.
2. Add every required variable from the table above, plus any optional ones you want to change.
3. Save the group.

**Watch for this:** a variable set on a service's own **Environment** tab overrides the group's
value. If you set `DATABASE_URL` on the web service itself, the service quietly connects to
that database instead of the one in the group. Keep `DATABASE_URL` in the group only.

### 3. Create the web service

1. Choose **New**, then **Web Service**, and connect the repository.
2. Set these fields:
   - **Runtime:** Docker
   - **Branch:** the branch you deploy from. The primary branch is `master`.
   - **Dockerfile Path:** `Dockerfile.prod`
   - **Docker Build Context Directory:** `.`
   - **Docker Command:** leave blank. The image's `CMD` runs `./start_production.sh`.
   - **Health Check Path:** `/healthz/`
3. Choose an instance type. Start with the Starter instance, 512 MB of memory. Gunicorn runs two
   workers by default. If the service runs out of memory, set `GUNICORN_WORKERS=1` in the
   environment group. See [Out of memory](#troubleshooting).
4. Under **Linked Environment Groups**, link the group from the previous step.
5. Create the service. The first build takes a few minutes. The build installs dependencies and
   runs `collectstatic`, so the build log shows the static files being collected.

The health check goes to `/healthz/`. The app answers that path before it checks `ALLOWED_HOSTS`
or redirects to HTTPS, so Render's probe works without a host header.

### Instance size and workers

Gunicorn runs `GUNICORN_WORKERS` processes, and each one holds its own copy of the app. On a
512 MB instance, two workers fit for a small site, but the margin is not large. Watch the memory
graph after the first busy period. If it runs close to the limit, set `GUNICORN_WORKERS=1`.

## Custom domain (optional)

1. In the web service, add your domain under **Custom Domains**. Follow Render's instructions for
   the DNS records it shows.
2. Update the environment group:
   - `ALLOWED_HOSTS=scores.example.org`
   - `CSRF_TRUSTED_ORIGINS=https://scores.example.org`
3. Redeploy so the new values take effect.

`RENDER_EXTERNAL_HOSTNAME` adds the `onrender.com` hostname to both settings automatically, so
you don't need to list it. Add a `www` host or any other hostname the same way as the domain
above.

**HSTS caution.** The default `SECURE_HSTS_SECONDS` is one year, and the app also sends
`includeSubDomains` and `preload`. Browsers that see the header keep it for that long and refuse
plain HTTP to the host. Before you keep the default, confirm HTTPS works on the custom domain
from a few browsers. For the first deploy, or if you're unsure, set `SECURE_HSTS_SECONDS=300`,
then raise it once the domain works. Set it to `0` to send no HSTS header at all.

## Run a single instance

Keep the web service at **one instance**. Migrations run when the container starts, and nothing
locks them. If two instances start together, both run `migrate`. One of them can fail and
crash-loop until Render restarts it.

If you need more than one instance later, move the migration step out of the start script:

1. Set Render's **Pre-Deploy Command** to `python manage.py migrate --noinput`. Render runs it
   once per deploy, before it starts the new instances.
2. Remove the `migrate` line from `start_production.sh`.

Until then, don't scale the service past one instance.

A deploy can also overlap the old and new containers for a short time. The new container's
`migrate` then runs while the old one still serves requests. Write migrations so the old code
still works against the new schema.

## First deploy

### Watch the deploy logs

Open the web service's **Logs** tab and check for these lines, in order:

```
Operations to perform:
  Apply all migrations: ...
Running migrations:
  ...
```

Then gunicorn reports that it is listening on the bound port. If the logs end with a
`RuntimeError` that names a variable, fix the environment group and redeploy. See
[Troubleshooting](#troubleshooting).

### Create a superuser

Open the web service's **Shell** in Render and run:

```bash
python manage.py createsuperuser
```

Use this account to sign in at `/admin/`.

### Load the initial data

Run these commands in this order from the Render Shell. The lookup commands use `get_or_create`,
so running them again is safe. Run each import command once per file.

| Command | What it does | Needed on a new site |
|---|---|---|
| `python manage.py initgroups` | Creates the **Fair runners**, **Judges**, and **Teachers** groups and grants their permissions. | Yes, first. `importteachers` and `importjudges` fail without the Teachers and Judges groups. |
| `python manage.py initfaircategories` | Creates the categories and subcategories, the divisions (Middle School, High School), and the ethnicities. | Yes, before `importprojects`, which looks up subcategories, divisions, and ethnicities. You can edit these in the admin afterward. |
| `python manage.py initjudges` | Creates the judge fair-experience and education choices, with their long descriptions. | Yes, before `importjudges`. Without it, `importjudges` creates bare rows with no long descriptions. |
| `python manage.py importteachers <file>` | Creates teacher accounts in the Teachers group, each with a school. | Yes, before `importprojects`. Students are linked to teachers by last name. |
| `python manage.py importprojects <file>` | Creates projects and their students. | Yes. The whole file is one transaction, so one bad row rolls back the entire import. |
| `python manage.py importjudges <file>` | Creates judge accounts with their categories, divisions, education, and experience. | If you load judges from a file. Otherwise create them in the admin. |
| `python manage.py assignjudges` | Assigns judges to projects. The admin's project action does the same. | After judges, projects, and the judging rubric all exist. |

`initgroups` also creates the Teachers group that `importteachers` needs, so run it first.

Import commands read a file from the container's file system, so the file has to be on the
instance first. This guide doesn't assume the Render Shell can upload a file from your laptop.
Options include pasting the contents into a file in the shell, or fetching the file from storage
you control. Don't commit teacher or student data to the repository.

**Judging rubric.** `assignjudges` needs a rubric whose name matches the `RUBRIC_NAME` setting,
`Judging Form` by default. Without one, the command has no rubric to assign against. The repository
ships a rubric named `Judging Form` in `apps/rubrics/fixtures/rubric.json`. Load it with
`python manage.py loaddata apps/rubrics/fixtures/rubric.json`, or build the rubric in the admin.
Check its questions against what your judges use before judging starts.

### Set the fair settings

The fair's settings live in django-constance, not in environment variables. Sign in to
`/admin/constance/config/` as the superuser and set:

| Setting | Default | Meaning |
|---|---|---|
| `FAIR_NAME` | `Science Fair` | The name of the fair. |
| `FAIR_ABBR` | `SF` | The abbreviation of the fair's name. |
| `JUDGES_PER_PROJECT` | `3` | Judges that should judge each project. |
| `PROJECTS_PER_JUDGE` | `5` | Minimum projects assigned to each judge. |
| `JUDGING_ACTIVE` | off | Check this during judging. |
| `RUBRIC_NAME` | `Judging Form` | The name of the rubric judges use. |

### Send a test email

Check the Resend setup with the Django test command:

```bash
python manage.py sendtestemail you@example.com
```

Add `--admins` to send the test to the addresses in `ADMINS` instead. That also checks the
`ADMINS` value. If the email doesn't arrive, see [Troubleshooting](#troubleshooting).

## Subsequent deploys

With auto-deploy on, every push to the deploy branch starts a build. Render builds the image,
starts the new container, and runs `start_production.sh`. That runs `migrate --noinput` and then
gunicorn. You don't run migrations by hand.

Check the deploy logs for the same lines as the first deploy.

## Known limitations

- **Bulk email runs inside the web request.** The teacher notification and the admin's "Send
  password reset links" action send every message before the response returns. A very large list
  can take longer than `GUNICORN_TIMEOUT` (120 seconds by default). Then gunicorn kills the worker
  mid-send, and only part of the list may get email. The bulk email issue is
  [#112](https://github.com/kbaskett248/fair_scoring_site/issues/112).
- **Teacher passwords from `importteachers` don't work.** `create_teacher` stores the value from
  the `Password` column or the `--password` option as plain text, not as a hash. A teacher can't
  sign in with that password, and the plain text sits in the database. Until the import is fixed,
  have each teacher use the "Lost password?" link on the sign-in page. Or select the teachers in
  the admin and run **Send password reset links to selected users**.
- **One web instance.** See [Run a single instance](#run-a-single-instance).
- **No file storage.** The app doesn't keep uploaded files. The container's file system resets on
  each deploy, so don't add file fields without adding storage first.

## Troubleshooting

**`DisallowedHost` in the logs, or a 400 response.** The request's `Host` header isn't in
`ALLOWED_HOSTS`. Add the hostname to `ALLOWED_HOSTS` in the environment group. For a custom
domain, see [Custom domain](#custom-domain-optional).

**CSRF failure when signing in, or "CSRF verification failed."** The origin of the page isn't in
`CSRF_TRUSTED_ORIGINS`. Django compares full origins, so the value needs the scheme, like
`https://scores.example.org`. A value without `https://` doesn't match.

**Email not sending.**
- Check the `EMAIL_*` variables in the environment group. The host must be `smtp.resend.com`, the
  user must be `resend`, and the password must be the API key.
- Check that `EMAIL_USE_TLS` and `EMAIL_USE_SSL` aren't both `true`.
- Check that `DEFAULT_FROM_EMAIL` uses the verified domain.
- Confirm the domain shows as verified in Resend.
- Run `python manage.py sendtestemail you@example.com` from the Render Shell. Its error shows the
  SMTP failure.

**Error emails don't arrive.** Django sends errors to `ADMINS` only when `DEBUG` is off, which it
is in production. Set `ADMINS` in the environment group. An entry without an `@` stops startup.

**Out of memory, or the instance restarts under load.** Set `GUNICORN_WORKERS=1` in the
environment group. Each worker holds its own copy of the app, so one worker uses roughly half the
memory of two.
If the restarts continue, use a larger instance. `GUNICORN_MAX_REQUESTS` also restarts workers
periodically, which limits memory growth over time.

**Startup fails with `RuntimeError: Required environment variable NAME is not set`.** The variable
named in the message is missing from the environment group, or it's set to an empty value. Add
it, then redeploy.

**Startup fails with `RuntimeError: Environment variable NAME must be a boolean` or `must be an
integer`.** The variable has a value the app can't read. Use the values in the table above.

## Local production-like runs

### Development with Docker Compose

`docker-compose.yml` runs the site against a local PostgreSQL 17 database, with the development
settings in `docker/compose_settings.py`. This isn't the production image. It runs
`runserver`, shows debug pages, and writes email to `app-messages/` in the repository.

```bash
docker compose up --build
```

Open http://localhost:8000/. The container runs migrations at start. To create a superuser:

```bash
docker compose exec web python manage.py createsuperuser
```

Stop the stack with `docker compose down`. Add `-v` to delete the database volume too.

### Production image locally

Build `Dockerfile.prod` and run it against a local database. The CI job `docker-smoke-test` in
`.github/workflows/test-suite.yaml` builds this same file.

1. Start the database on the Compose network:

   ```bash
   docker compose up -d db
   ```

2. Copy `.env.example` to `.env.prod` and fill in the values. Use `db` as the database host, since
   the container reaches the database by its Compose service name:

   ```
   DATABASE_URL=postgresql://postgres:postgres@db:5432/fair_scoring_site
   ```

   Docker reads `--env-file` values literally, so don't put quotes around them. `.dockerignore`
   keeps `.env` files out of the image.

3. Build and run the image on the Compose network:

   ```bash
   docker build -f Dockerfile.prod -t fair-scoring-site:local .
   docker run --rm -p 8000:8000 --env-file .env.prod \
     --network fair_scoring_site_default fair-scoring-site:local
   ```

4. Request the site with the headers the CI smoke test uses. The app redirects plain HTTP to HTTPS,
   so a browser on `http://localhost:8000` can't sign in. The session cookies are secure.

   ```bash
   curl -i -H 'Host: localhost' -H 'X-Forwarded-Proto: https' http://localhost:8000/healthz/
   curl -i -H 'Host: localhost' -H 'X-Forwarded-Proto: https' http://localhost:8000/accounts/login/
   ```

   `/healthz/` answers without the host or HTTPS checks. Make sure `ALLOWED_HOSTS` in `.env.prod`
   includes `localhost`, or the other request returns a 400.

Stop the container with Ctrl-C. Stop the database with `docker compose down`.
