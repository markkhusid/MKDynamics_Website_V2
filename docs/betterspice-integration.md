# BetterSPICE on mkdynamics.net

Notes for Mark and for later edits that add a live circuit. This file is not a page in the book. `myst.yml` excludes it.

The worked example is the 12 V to 5 V buck. The page embeds the official BetterSPICE example, not a hand-built placeholder:

`Sections/Electronics/Live_Circuits/` holds the other eleven circuits from the same set.

`Sections/Electronics/Power_Electronics/Power_Supplies/Buck_12V_to_5V/buck_12V_to_5V.md`

The directive argument for an official example is `u=examples/<id>.bsc`. The viewer resolves that against itself (`https://bspicesim.com/view/examples/<id>.bsc`). A circuit built or imported on this machine still uses **File → Share link** and a `#c=` payload. The desktop app is what produces that payload and the import report. Do not invent either one.

## Share link

In BetterSPICE, use **File → Share link**. The dialog copies an address on `https://bspicesim.com/view/`. The circuit is inside the address, after the `#`, compressed. Nothing is uploaded.

Use that long link. It looks like:

`https://bspicesim.com/view/#c=<payload>`

Paste `<payload>` (the text after `#c=`) into the `{betterspice}` directive. A link longer than about 2,000 characters is marked long, because some chat apps cut those. A circuit that needs more than about 60,000 characters is too big for a link. In that case use **File → Export interactive HTML** and read the license section below before hosting the file.

Do not use the short link from the web app at `app.bspicesim.com`. That dialog stores a copy of the circuit and returns a short link. Each short link is kept for a year, and it opens the full app. The app cannot be embedded. See below.

Manual: [Export and reports, section 68.4](https://bspicesim.com/manual/s68).

## Embed URL and Open URL

Both addresses use the official viewer, `https://bspicesim.com/view/`. Do not point an iframe at `https://app.bspicesim.com/`. On 5 December 2026 that host sent `frame-ancestors 'self'`, so a browser will refuse to show it inside another site.

| Use | URL |
| --- | --- |
| Iframe on the page | `https://bspicesim.com/view/?embed#c=<payload>` |
| Link that opens a tab | `https://bspicesim.com/view/#c=<payload>` |

The `{betterspice}` directive writes both from one payload. The Open link has no `?embed`.

`#u=<url-to-.bsc>` works the same way when the file's host sends `Access-Control-Allow-Origin`, so the viewer on bspicesim.com can fetch it:

`https://bspicesim.com/view/?embed#u=https://www.mkdynamics.net/.../circuit.bsc`

A check of `https://www.mkdynamics.net/` on 5 December 2026 did not show that header. A `.bsc` file on this site will not load in the viewer until the server sends it. The `#c=` form does not need that header, because the circuit is in the fragment and nothing is fetched.

The try page shows the same embed shape: [bspicesim.com/try](https://bspicesim.com/try).

## What the directive does

`plugins/betterspice.mjs` is registered under `project.plugins` in `myst.yml`. A page embeds a circuit with:

````
```{betterspice} YOUR_SHARE_PAYLOAD
:title: BetterSPICE live buck converter
Live BetterSPICE viewer. Use Run / Pause, change a value in the inspector, or press Revert edits to get back the original circuit.
```
````

- The argument is the `#c=` payload, or a full `https://bspicesim.com/view/#c=...` or `#u=...` URL.
- `:title:` is the iframe title.
- The body is the caption.
- `YOUR_SHARE_PAYLOAD` is the placeholder. The directive then shows a warning, and the frame source still contains that text so it is obvious the circuit is not connected yet.
- Under the frame, every embed gets the sentence that points at **Open in BetterSPICE**. That link is a normal anchor, so it still works when the browser blocks the iframe.
- An `app.bspicesim.com` URL is refused.

mystmd 1.14.0 does not treat `` ```{raw} html `` as HTML. The build warns `unknown format for raw content: html` and prints the markup as text. Use the directive.

### Theme limits

The book theme renders the directive with its iframe component. That component sets `src`, `title`, and a responsive width. It does not copy `loading="lazy"` or a pixel height onto the iframe element. The component also sets `allow="autoplay"`.

`styles/clickable-images.css` is the site stylesheet (`site.options.style` in `myst.yml`). The `.betterspice-embed` rules make the theme's aspect-ratio box 560px tall, full width of the column, with a dark border. 560px is inside the 500–600px range used for these teaching embeds. `loading="lazy"` cannot be added without replacing the book theme.

## Server change Mark has to make

The live site's `Content-Security-Policy` blocks the embed. A response from `https://www.mkdynamics.net/` on 5 December 2026 included:

```
frame-src 'self' https://mybinder.org https://*.mybinder.org
```

The rest of that header was:

```
default-src 'self'; script-src 'self' 'unsafe-inline' 'unsafe-eval' https://cdn.jsdelivr.net https://cdnjs.cloudflare.com https://www.googletagmanager.com https://www.google-analytics.com https://mybinder.org https://*.mybinder.org https://*.jupyter.org https://*.repo2docker.org; style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://cdnjs.cloudflare.com; img-src 'self' data: blob: https:; font-src 'self' data: https://cdn.jsdelivr.net https://cdnjs.cloudflare.com; connect-src 'self' https://www.google-analytics.com https://*.google-analytics.com https://*.analytics.google.com https://mybinder.org https://*.mybinder.org wss://*.mybinder.org https://*.jupyter.org wss://*.jupyter.org https://cdn.jsdelivr.net; frame-src 'self' https://mybinder.org https://*.mybinder.org; worker-src 'self' blob:; base-uri 'self'; form-action 'self'
```

Add `https://bspicesim.com` to `frame-src`:

```
frame-src 'self' https://mybinder.org https://*.mybinder.org https://bspicesim.com
```

This header is not set anywhere in this repository. It is not in `myst.yml`, the stylesheets, or the page sources. Pulling the site does not change it. The change is on the web server (or the proxy in front of it) that serves mkdynamics.net. Do not invent a server config in the repo for it.

Until that change is in place, readers use the Open in BetterSPICE link.

## Fallbacks

- **File → Export image (SVG / PNG).** SVG stays sharp. Put the file in an `images/` folder next to the page and include it with `{figure}`, the same way the other power-supply pages do. Manual: [s68](https://bspicesim.com/manual/s68) and [Bring work in and out](https://bspicesim.com/manual/s13).
- **CSV.** Right-click a scope and choose Export CSV, or use Export CSV in the Analysis view. `scopeN.csv` is time plus one column per trace.
- **File → Export interactive HTML.** One `.html` file with the viewer, the engine, and the circuit. The manual describes it as about 3.7 MB. It opens from disk with no network. Hosting that file on mkdynamics.net redistributes BetterSPICE's engine. The license is AGPL v3 with the Commons Clause, so the notice rules apply. Iframing `https://bspicesim.com/view/` does not redistribute the engine. License: [bspicesim.com/license](https://bspicesim.com/license).

## LTspice

BetterSPICE imports an LTspice schematic. **File → Import** (or Import on the toolbar) reads a `.asc` file, along with KiCad, EasyEDA, Altium, Multisim, and SPICE netlists. Manual: [Importing KiCad and EasyEDA Pro](https://bspicesim.com/manual/s67).

## Checklist for a new animated circuit page

1. Draw the circuit in BetterSPICE with generic teaching values. Do not bring in course write-ups (including ASU EEE 572) or employer designs.
2. **File → Share link.** Keep the long `https://bspicesim.com/view/#c=...` link. Ignore the web app's short link.
3. If the dialog says the link is too big (over about 60,000 characters), export interactive HTML and follow the license note above before hosting it.
4. Add a page under Power Supplies, next to the other converter pages. Register the file in `project.toc` in `myst.yml`, and add a card on `Sections/Electronics/Power_Electronics/Power_Supplies/power_supplies__HEAD__.md`.
5. Embed it with one `{betterspice}` directive. Give it a `:title:`. Leave `YOUR_SHARE_PAYLOAD` in place until the real payload exists, so the warning stays visible.
6. Write the explanation on the page. Optional static export goes in `images/` beside the page.
7. A `#u=` link to a `.bsc` on this host also needs `Access-Control-Allow-Origin` on the server.
8. Build with mystmd 1.14.0 (`myst build --html`). That is the version recorded in `_build/html/config.json`. The build should not report a new warning on the page.
9. The iframe stays blank on the public site until `https://bspicesim.com` is on `frame-src`. Say so in the pull request. Mark updates the server himself. A pull of this repo does not do it.

## Sources

- [Export and reports (share link, image, CSV, interactive HTML)](https://bspicesim.com/manual/s68)
- [Bring work in and out](https://bspicesim.com/manual/s13)
- [Import, including LTspice `.asc`](https://bspicesim.com/manual/s67)
- [Try the viewer](https://bspicesim.com/try)
- [License (AGPL v3 with the Commons Clause)](https://bspicesim.com/license)
