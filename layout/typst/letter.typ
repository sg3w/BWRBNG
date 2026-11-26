// Anschreiben als PDF – angelehnt an DIN 5008 (Form B).
//
// Aufruf aus der Repository-Wurzel:
//   typst compile --root . --input uid=<uid> layout/typst/letter.typ applications/<uid>/output/anschreiben.pdf
// Optional: --input date=YYYY-MM-DD (sonst heutiges Datum)
//
// Quellen (STORAGE.md):
//   /profile/contact.yaml                 Absender
//   /config/pdf.yaml (typst.*)            Schrift, Größe, Papier
//   /applications/<uid>/work/analysis.json  Empfänger, Sprache
//   /applications/<uid>/output/application.md  Betreff und Text

#import "@preview/cmarker:0.1.10"

#let uid = sys.inputs.at("uid", default: none)
#if uid == none { panic("Bitte --input uid=<uid> angeben") }
#let app = "/applications/" + uid

#let me = yaml("/profile/contact.yaml")
#let analysis = json(app + "/work/analysis.json")
#let lang = if analysis.language == none { "de" } else { analysis.language }
#let layout-cfg = yaml("/config/pdf.yaml").at("typst", default: (:))

// ---------- Text aus application.md ----------
#let md-lines = (
  read(app + "/output/application.md")
    .replace("\r", "")
    .split("\n")
    .filter(l => not (l.trim().starts-with("<!--") and l.trim().ends-with("-->")))
)

#let subj-idx = md-lines.position(l => l.trim().starts-with("Betreff:"))
#let subject = if subj-idx == none { none } else {
  md-lines.at(subj-idx).trim().slice("Betreff:".len()).trim()
}
#let body-lines = if subj-idx == none { md-lines } else {
  md-lines.slice(0, subj-idx) + md-lines.slice(subj-idx + 1)
}

// Einfache Zeilenumbrüche innerhalb eines Blocks (Grußformel + Name) als
// harte Umbrüche erhalten. Absätze stehen laut agents/writer.md in einer Zeile.
#let is-item(l) = l.trim().starts-with("- ")
#let body-md = {
  let out = ()
  for (i, l) in body-lines.enumerate() {
    let next = body-lines.at(i + 1, default: "")
    if l.trim() != "" and next.trim() != "" and not is-item(l) and not is-item(next) {
      out.push(l + "\\")
    } else {
      out.push(l)
    }
  }
  out.join("\n").trim()
}

// ---------- Datum ----------
#let date = {
  let d = sys.inputs.at("date", default: none)
  if d == none { datetime.today() } else {
    let p = d.split("-").map(int)
    datetime(year: p.at(0), month: p.at(1), day: p.at(2))
  }
}
#let months-de = ("Januar", "Februar", "März", "April", "Mai", "Juni", "Juli",
  "August", "September", "Oktober", "November", "Dezember")
#let date-text = if lang == "de" {
  str(date.day()) + ". " + months-de.at(date.month() - 1) + " " + str(date.year())
} else {
  date.display("[day padding:none] [month repr:long] [year]")
}

// ---------- Empfänger ----------
#let recipient = {
  let c = analysis.company
  let p = analysis.contact
  let lines = ()
  let org = if c.at("intermediary", default: none) != none { c.intermediary } else { c.name }
  if org != none { lines.push(org) }
  if p.name != none {
    let sal = p.at("salutation", default: none)
    lines.push(if sal == none { p.name } else { sal + " " + p.name })
  }
  let addr = c.at("address", default: none)
  if addr != none { lines += addr.split("\n") } else if c.at("location", default: none) != none {
    lines.push(c.location)
  }
  lines
}

// ---------- Seite ----------
#set document(title: if subject == none { "Anschreiben" } else { subject }, author: me.name)
#set page(
  paper: layout-cfg.at("paper", default: "a4"),
  margin: (left: 25mm, right: 20mm, top: 20mm, bottom: 22mm),
  footer: context {
    let total = counter(page).final().first()
    if total > 1 {
      set text(8pt)
      align(right, counter(page).display("1 / 1", both: true))
    }
  },
)
#set text(
  font: layout-cfg.at("font", default: "Libertinus Serif"),
  size: eval(layout-cfg.at("font_size", default: "11pt")),
  lang: lang,
  hyphenate: true,
)
#set par(justify: false, leading: 0.65em, spacing: 1.1em)

#let opt(k) = me.at(k, default: none)

// Kopfbereich: Absender rechts, Anschriftfeld links (45 mm von oben), Datum
#block(height: 85mm, width: 100%)[
  #place(top + right)[
    #set align(right)
    #set text(9pt)
    #text(12pt, weight: "bold", me.name) \
    #if opt("headline") != none [#opt("headline") \ ]
    #v(2mm)
    #me.street \
    #me.postal_code #me.city \
    #me.phone \
    #me.email
    #if opt("website") != none [\ #opt("website")]
  ]
  #place(top + left, dy: 25mm)[
    #block(width: 85mm)[
      #text(7pt, underline(me.name + " · " + me.street + " · " + str(me.postal_code) + " " + me.city))
      #v(2mm)
      #recipient.join(linebreak())
    ]
  ]
  #place(bottom + right)[#me.city, #date-text]
]

#if subject != none {
  text(weight: "bold", subject)
  v(6mm)
}

#cmarker.render(body-md, smart-punctuation: true)
