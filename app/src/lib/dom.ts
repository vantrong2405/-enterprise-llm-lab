/** Wrap the first occurrence of each phrase in <mark>, inside single text nodes (longest phrase first). */
export function highlightIn(el: HTMLElement, phrases: string[]) {
  const ps = phrases.map((p) => p.replace(/\*/g, "")).filter(Boolean).sort((a, b) => b.length - a.length);
  const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
  const nodes: Text[] = [];
  while (walker.nextNode()) nodes.push(walker.currentNode as Text);
  for (const p of ps) {
    for (const n of nodes) {
      if (!n.parentNode || (n.parentNode as HTMLElement).tagName === "MARK") continue;
      const i = n.nodeValue!.toLowerCase().indexOf(p.toLowerCase());
      if (i < 0) continue;
      const mid = n.splitText(i);
      mid.splitText(p.length);
      const mark = document.createElement("mark");
      mid.parentNode!.replaceChild(mark, mid);
      mark.appendChild(mid);
      break;
    }
  }
}
