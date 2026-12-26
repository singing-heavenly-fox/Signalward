/* Signalward — unified diff renderer */

export class DiffViewer {
  constructor(containerEl) {
    this.container = containerEl;
  }

  render(diffText) {
    this.container.innerHTML = "";
    if (!diffText || diffText.trim() === "") {
      this.container.innerHTML = `<div class="empty-state"><div style="font-size:40px;margin-bottom:10px">✨</div><div>No changes detected.</div></div>`;
      return;
    }

    const lines = diffText.split("\n");
    const frag = document.createDocumentFragment();

    let leftNo = 0;
    let rightNo = 0;

    for (const raw of lines) {
      const row = document.createElement("div");
      row.className = "diff-line";

      const ln = document.createElement("div");
      ln.className = "diff-ln";

      const content = document.createElement("div");
      content.className = "diff-content";
      content.textContent = raw;

      if (raw.startsWith("--- ") || raw.startsWith("+++ ") || raw.startsWith("@@")) {
        row.classList.add("diff-hdr");
        ln.textContent = "";
      } else if (raw.startsWith("+")) {
        rightNo += 1;
        row.classList.add("diff-add");
        ln.textContent = "";
        content.textContent = raw.slice(1);
      } else if (raw.startsWith("-")) {
        leftNo += 1;
        row.classList.add("diff-rem");
        ln.textContent = leftNo;
        content.textContent = raw.slice(1);
      } else if (raw.startsWith(" ")) {
        leftNo += 1;
        rightNo += 1;
        ln.textContent = leftNo;
        content.textContent = raw.slice(1);
      } else {
        ln.textContent = "";
      }

      row.append(ln, content);
      frag.appendChild(row);
    }

    this.container.appendChild(frag);
  }
}
