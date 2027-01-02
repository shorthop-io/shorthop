import { Fragment, type ReactNode } from "react";
import { raw, rawCount } from ".";

/** A sentence with elements inside it: `<T k="Add a route under <a>Routing</a>." c={{ a: (x) => <Link to="/routing">{x}</Link> }} />`.
 *  `v` fills {placeholders}, with text or elements. A tag nobody handles shows as its text.
 *  With `n` and `one` it is a count, like tn(); `{n}` is filled in. */
export function T({ k, n, one, c = {}, v = {} }: {
  k: string; n?: number; one?: string; c?: Record<string, (children: ReactNode) => ReactNode>; v?: Record<string, ReactNode>;
}) {
  return <>{n !== undefined && one ? parse(rawCount(n, one, k), c, { n, ...v }) : parse(raw(k), c, v)}</>;
}

function parse(text: string, c: Record<string, (x: ReactNode) => ReactNode>, v: Record<string, ReactNode>): ReactNode[] {
  const out: ReactNode[] = [];
  let last = 0;
  for (const m of text.matchAll(/<(\w+)>(.*?)<\/\1>|\{(\w+)\}/g)) {
    if (m.index > last) out.push(text.slice(last, m.index));
    const inner = m[1] ? <>{parse(m[2], c, v)}</> : null;
    out.push(<Fragment key={m.index}>{m[1] ? (c[m[1]] ? c[m[1]](inner) : inner) : m[3] in v ? v[m[3]] : m[0]}</Fragment>);
    last = m.index + m[0].length;
  }
  if (last < text.length) out.push(text.slice(last));
  return out;
}
