// Lebenslauf als PDF aus profile/cv.md und profile/contact.yaml.
//
// Aufruf aus der Repository-Wurzel:
//   typst compile --root . layout/typst/cv.typ "profile/attachments/Lebenslauf_<Name>.pdf"
//
// Ergebnis gehört nach profile/attachments/ (feste Anlage, vom Benutzer gepflegt).

#import "@preview/cmarker:0.1.10"

#let me = yaml("/profile/contact.yaml")
#let cfg = yaml("/config/pdf.yaml").at("typst", default: (:))

// HTML-Kommentare entfernen, erste Überschrift ("# Lebenslauf") ersetzen wir durch den Kopf
#let md = (
  read("/profile/cv.md")
    .replace(regex("(?s)<!--.*?-->"), "")
    .replace(regex("(?m)^# .*$"), "", count: 1)
    .trim()
)

#set document(title: "Lebenslauf " + me.name, author: me.name)
#set page(
  paper: cfg.at("paper", default: "a4"),
  margin: (x: 22mm, top: 20mm, bottom: 20mm),
  footer: context {
    set text(8pt, fill: luma(110))
    me.name + " · Lebenslauf"
    h(1fr)
    counter(page).display("1 / 1", both: true)
  },
)
#set text(font: cfg.at("font", default: "Libertinus Serif"), size: 10.5pt, lang: "de")
#set par(justify: false, leading: 0.6em, spacing: 0.9em)
#show heading.where(level: 2): it => {
  v(5mm)
  block(below: 3mm, text(13pt, weight: "bold", it.body))
  line(length: 100%, stroke: 0.5pt + luma(150))
}
#show heading.where(level: 3): it => block(above: 4mm, below: 2mm, text(11pt, weight: "bold", it.body))

#grid(
  columns: (1fr, auto),
  [
    #text(22pt, weight: "bold", me.name) \
    #if me.at("headline", default: none) != none { text(11pt, me.headline) }
  ],
  align(right, text(9pt)[
    #me.street \
    #me.postal_code #me.city \
    #me.phone \
    #me.email
    #if me.at("website", default: none) != none [\ #me.website]
  ]),
)

#cmarker.render(md, smart-punctuation: true)
