# The page

The page that `steno page` and onboarding open. React and TypeScript, built with Vite.

**Using Steno needs none of this.** The built page is committed in [`plugin/ui/`](../plugin/ui), and [`page.py`](../plugin/context-layer/onboarding/page.py) serves it on the person's own computer. After a change here, run `npm run build` and commit both folders. It needs Node 22.12 or later.

- **Add a page:** write it in `src/pages/`, then add one line to `PAGES` in `src/App.tsx`.
- **Show more data:** add it to `state()` in `page.py`, and to `State` in `src/api.ts`. The page asks for it every two seconds.
- **Work on it:** start `steno page`, then `STENO_PAGE=http://127.0.0.1:<port> npm run dev`, and add the `#...` from Steno's link to the address.

The page can answer and correct setup questions, through the same rules as Claude. Everything else is read-only.
