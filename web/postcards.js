// A photo link opens the same question. Answers stay in this tab until reload.
const $ = id => document.getElementById(id);
const cards = JSON.parse($("card-data").textContent);
const answers = new Map();
const cardIndex = () => Math.max(0, cards.findIndex(c => c.slug === new URL(location.href).searchParams.get("card")));
let current = cardIndex();

function el(tag, text, cls) {
  const n = document.createElement(tag);
  if (text) n.textContent = text;
  if (cls) n.className = cls;
  return n;
}
function photo(c, alt, small = false) {
  const img = el("img");
  img.src = "./photos/" + (small ? "small/" : "") + c.slug + ".webp";
  img.alt = alt;
  return img;
}
function show(i, move = false) {
  current = i;
  const c = cards[i], done = answers.has(i), choice = answers.get(i);
  $("full-photo").href = c.source;
  $("full-photo").replaceChildren(photo(c, c.alt));
  // Reviewed credit markup comes from scripts/postcards.py, never from the URL.
  $("photo-credit").innerHTML = c.credit + " · Cropped preview";
  $("progress").textContent = "Photo quiz · " + (i+1) + " of " + cards.length;
  $("question").textContent = c.question;
  $("choices").replaceChildren(...c.choices.map((label, j) => {
    const b = el("button");
    b.append(el("span", "ABC"[j]), label);
    b.onclick = () => answer(j);
    b.disabled = done;
    return b;
  }));
  $("choices").hidden = done;
  $("reveal").hidden = done;
  $("answer").hidden = !done;
  $("answer").replaceChildren();
  if (done) {
    const verdict = choice === null ? "Answer" : choice === c.answer ? "Correct" : "You picked “" + c.choices[choice] + "”";
    const links = el("p", "", "story-links");
    const read = el("a", "Read the register entry");
    read.href = "./?place=" + c.id;
    const more = el("a", c.more_label);
    more.href = "./" + c.more;
    const share = el("a", c.slug === "halifax-clock" ? "Compare the 1948 and 2005 photos" : "Open the photo story");
    share.href = "./postcards/" + c.slug + "/";
    links.append(read, more, share);
    $("answer").append(el("p", verdict + " · " + c.choices[c.answer], "verdict"),
      el("h3", c.name), el("p", c.location, "where"), el("p", c.story), links);
  }
  let right = 0, tried = 0;
  for (const [n, pick] of answers) {
    if (pick !== null) tried++;
    if (cards[n].answer === pick) right++;
  }
  $("score").textContent = answers.size
    ? (answers.size === cards.length ? "Album complete" : answers.size + " of " + cards.length + " stories opened") + (tried ? " · " + right + " of " + tried + " guesses correct" : " · No guesses yet")
    : "Take a guess or pick a photo below.";
  $("again").hidden = !answers.size;
  $("advance").textContent = answers.size === cards.length ? "Next story →" : "Next photo →";
  [...$("film").children].forEach((b, j) => {
    b.setAttribute("aria-pressed", String(j === i));
    b.querySelector("span").textContent = (answers.has(j) ? "✓ " : "") + cards[j].name;
  });
  if (move) {
    $("question").focus({preventScroll:true});
    $("postcards").scrollIntoView({block:"start"});
  }
}
function setCard(i) {
  const url = new URL(location.href);
  url.searchParams.set("card", cards[i].slug);
  url.searchParams.delete("place");
  url.hash = "postcards";
  history.replaceState(null, "", url);
}
function answer(pick) {
  if (answers.has(current)) return;
  answers.set(current, pick);
  setCard(current);
  show(current);
  $("answer").focus();
}
cards.forEach((c, i) => {
  const b = el("button");
  b.append(photo(c, "", true), el("span"));
  b.onclick = () => { setCard(i); show(i, true); };
  $("film").append(b);
});
$("reveal").onclick = () => answer(null);
$("advance").onclick = () => {
  let i = (current + 1) % cards.length;
  while (answers.size < cards.length && answers.has(i)) i = (i + 1) % cards.length;
  setCard(i);
  show(i, true);
};
$("again").onclick = () => { answers.clear(); setCard(0); show(0, true); };
window.addEventListener("popstate", () => show(cardIndex()));
show(current);
document.querySelector(".quiz").hidden = false;
