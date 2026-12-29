# Explore before change

Before editing:
1. Read the relevant phase doc in `docs/phases/`, plus the FR/NFR ids and acceptance-criteria lines it touches.
2. Read the neighbouring files (same router/service/repository/feature folder) and copy their naming, structure, error handling and test style.
3. Search for an existing helper, schema, hook or component before writing a new one.
4. Check the current state of the code. Don't assume a file or function exists because a doc mentions it.

While changing:
- Make the smallest diff that satisfies the task. No drive-by refactors, renames or reformatting of untouched code.
- Don't add dependencies, abstractions or config for hypothetical needs.
- If the task conflicts with `requirements.md`, say so and ask instead of guessing.
