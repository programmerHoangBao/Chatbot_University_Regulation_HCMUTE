# Frontend setup

The React application uses Vietnamese as its default language. The initial page offers example questions and a question field. The chat request will be connected in a later task.

Use Node.js 20.19 or newer in the 20.x series, or 22.12 or newer. From the repository root, run

```powershell
Set-Location frontend
npm.cmd ci
npm.cmd run dev
```

Open the local address printed by Vite. Stop the server with `Ctrl+C`. To verify the production build, run `npm.cmd run build` from this directory. On macOS or Linux, use `npm` in place of `npm.cmd`.

## Run frontend tests

After `npm.cmd ci`, run `npm.cmd test` from `frontend` for a single Vitest run. Use `npm.cmd test -- tests/App.test.jsx` to run only the smoke checks. They use React Testing Library with jsdom and require no running servers or API keys.

The form check exercises the current Vietnamese interface. A separate check uses [mockChatFetch](tests/fixtures.js) to serve a synthetic event stream from the [shared contracts](../backend/examples/service_contracts.json). Call the helper in a test to stub `fetch` for the sample chat session. Vitest resets stubbed globals between tests and the setup file cleans up rendered components.
