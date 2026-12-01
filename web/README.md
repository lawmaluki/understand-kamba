This is a [Next.js](https://nextjs.org) project bootstrapped with [`create-next-app`](https://nextjs.org/docs/app/api-reference/cli/create-next-app).

## Getting Started

First, run the development server:

```bash
npm run dev
# or
yarn dev
# or
pnpm dev
# or
bun dev
```

Open [http://localhost:3000](http://localhost:3000) with your browser to see the result.

You can start editing the page by modifying `app/page.tsx`. The page auto-updates as you edit the file.

This project uses [`next/font`](https://nextjs.org/docs/app/building-your-application/optimizing/fonts) to automatically optimize and load [Geist](https://vercel.com/font), a new font family for Vercel.

## Learn More

To learn more about Next.js, take a look at the following resources:

- [Next.js Documentation](https://nextjs.org/docs) - learn about Next.js features and API.
- [Learn Next.js](https://nextjs.org/learn) - an interactive Next.js tutorial.

You can check out [the Next.js GitHub repository](https://github.com/vercel/next.js) - your feedback and contributions are welcome!

## Deploy on Netlify

The root `netlify.toml` configures the frontend build:

- Base directory: `web`
- Build command: `npm run build`
- Publish directory: `out` (relative to `web`)
- Node.js: 22

`next.config.ts` enables `output: "export"`, so Next.js generates the deployable
HTML, CSS, and JavaScript in `web/out`. Do not publish the repository root or
`.next` with this configuration. The Next.js server adapter is intentionally
skipped because the frontend calls a separate API from the browser.

The config also sets `NEXT_PUBLIC_API_BASE_URL` to the hosted Hugging Face API.
If overriding it in Netlify's environment settings, use an HTTPS URL reachable
by visitors. This value is embedded during the build, so changing it requires
a new deploy.

Deploy `main` with both the root `netlify.toml` and the static export settings
in `web/next.config.ts` committed. Check the deploy log for `npm run build`,
successful static page generation, and the `web/out` publish directory. After
deployment, verify `/` and `/why-this` load, and `/README.md` and
`/web/package.json` return 404 instead of exposing repository files.

For a manual deploy, run `npm ci` and `npm run build` inside `web` with the
production API URL set, then upload **only `web/out`** to the existing Netlify
site. Uploading the repository does not run its build command.

## Deploy on Vercel

The easiest way to deploy your Next.js app is to use the [Vercel Platform](https://vercel.com/new?utm_medium=default-template&filter=next.js&utm_source=create-next-app&utm_campaign=create-next-app-readme) from the creators of Next.js.

Check out our [Next.js deployment documentation](https://nextjs.org/docs/app/building-your-application/deploying) for more details.
