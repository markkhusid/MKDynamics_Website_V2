// One-line BetterSPICE embeds for MyST pages.
//
// ```{betterspice} PAYLOAD
// :title: Accessible name of the circuit
// Caption shown under the viewer.
// ```
//
// PAYLOAD is the text after #c= from File → Share link, or the whole
// https://bspicesim.com/view/#c=... address. A #u= URL to a .bsc file is
// accepted the same way. The directive writes the embed URL (?embed) and the
// Open in BetterSPICE URL (no ?embed) from that one value.
//
// The book theme draws this as its iframe component. That component sets src,
// title, and a responsive width. It does not forward loading="lazy" or a pixel
// height. styles/clickable-images.css sizes .betterspice-embed to 560px.

const VIEWER = 'https://bspicesim.com/view/';
const PLACEHOLDER = 'YOUR_SHARE_PAYLOAD';

function parseShare(raw) {
  const text = String(raw ?? '').trim();
  if (!text) {
    return { kind: 'c', value: PLACEHOLDER, placeholder: true };
  }
  if (/app\.bspicesim\.com/i.test(text)) {
    return {
      error:
        'This is an app.bspicesim.com link. That app sends frame-ancestors \'self\', so a page cannot iframe it. Use File → Share link and the long https://bspicesim.com/view/#c= address.',
    };
  }

  let fragment = text;
  if (/^https?:\/\//i.test(text)) {
    const hash = text.indexOf('#');
    fragment = hash >= 0 ? text.slice(hash + 1) : '';
  }
  if (fragment.startsWith('#')) fragment = fragment.slice(1);

  let kind = 'c';
  let value = fragment;
  if (fragment.startsWith('c=')) {
    value = fragment.slice(2);
  } else if (fragment.startsWith('u=')) {
    kind = 'u';
    value = fragment.slice(2);
  }

  const placeholder = !value || value === PLACEHOLDER || value.includes(PLACEHOLDER);
  if (/[\s"'<>]/.test(value)) {
    return {
      error:
        'The share payload contains spaces or quotes. Paste only the text after #c=, or the full https://bspicesim.com/view/#c= link.',
    };
  }
  return { kind, value, placeholder };
}

function viewerUrls(parsed) {
  const fragment = parsed.kind === 'u' ? `u=${parsed.value}` : `c=${parsed.value}`;
  return {
    embed: `${VIEWER}?embed#${fragment}`,
    open: `${VIEWER}#${fragment}`,
  };
}

function text(value) {
  return { type: 'text', value };
}

function paragraph(children) {
  return { type: 'paragraph', children };
}

const betterspiceDirective = {
  name: 'betterspice',
  doc: 'Embed the BetterSPICE browser viewer for a File → Share link.',
  arg: {
    type: String,
    required: true,
    doc: 'Share-link payload (the text after #c=), or a full https://bspicesim.com/view/#c= or #u= URL.',
  },
  options: {
    title: {
      type: String,
      doc: 'Title attribute for the iframe.',
    },
  },
  body: {
    type: String,
    doc: 'Caption under the viewer.',
  },
  run(data) {
    const parsed = parseShare(data.arg);
    if (parsed.error) {
      return [
        {
          type: 'admonition',
          kind: 'error',
          children: [paragraph([text(parsed.error)])],
        },
      ];
    }

    const { embed, open } = viewerUrls(parsed);
    const title = (data.options && data.options.title) || 'BetterSPICE live circuit';
    const caption = String(data.body || 'Live BetterSPICE viewer.').trim();
    const nodes = [];

    if (parsed.placeholder) {
      nodes.push({
        type: 'admonition',
        kind: 'warning',
        children: [
          paragraph([
            text(
              'Placeholder embed. The circuit payload is still YOUR_SHARE_PAYLOAD, so this frame will not show a circuit. Replace that argument with the text after #c= from File → Share link in BetterSPICE. If the frame stays empty after the payload is in place, the site Content-Security-Policy is still blocking https://bspicesim.com. Use the Open in BetterSPICE link under the frame.',
            ),
          ]),
        ],
      });
    }

    nodes.push({
      type: 'container',
      kind: 'figure',
      children: [
        {
          type: 'iframe',
          src: embed,
          title,
          width: '100%',
          class: 'betterspice-embed',
        },
        {
          type: 'caption',
          children: [text(caption)],
        },
      ],
    });

    nodes.push(
      paragraph([
        text('If the frame is empty, open the same circuit in its own tab: '),
        {
          type: 'link',
          url: open,
          children: [text('Open in BetterSPICE')],
        },
        text('.'),
      ]),
    );

    return nodes;
  },
};

const plugin = {
  name: 'BetterSPICE embed',
  directives: [betterspiceDirective],
};

export default plugin;
