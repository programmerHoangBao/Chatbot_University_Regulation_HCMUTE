# Frontend setup

The React application uses Vietnamese as its default language. The initial page offers example questions and a question field. The chat request will be connected in a later task.

Use Node.js 20.19 or newer in the 20.x series, or 22.12 or newer. From the repository root, run

```powershell
Set-Location frontend
npm.cmd ci
npm.cmd run dev
```

Open the local address printed by Vite. Stop the server with `Ctrl+C`. To verify the production build, run `npm.cmd run build` from this directory. On macOS or Linux, use `npm` in place of `npm.cmd`.
