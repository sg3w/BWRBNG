-- Pandoc-Lua-Filter für layout/latex/letter.latex (KOMA-Script scrlttr2).
--
-- Bereitet output/application.md (Format laut agents/writer.md) für den Brief vor:
--   * liest applications/<uid>/work/analysis.json  → Empfänger, Sprache
--   * entfernt die Zeile "Betreff: …"              → Variable subject
--   * erste Zeile mit Komma am Ende (Anrede)        → Variable opening
--   * letzter Absatz "Grußformel\nName"             → closing / signature-name
--   * Datum (Metadatum letter-date-iso oder heute)  → letter-date
-- Voraussetzung: pandoc ≥ 3.1.1 (pandoc.json), Aufruf aus der Repository-Wurzel.

local stringify = pandoc.utils.stringify
local null = pandoc.json.null

local function present(v) return v ~= nil and v ~= null and v ~= "" end

local function read_json(path)
  local f = io.open(path, "r")
  if not f then error("Datei fehlt: " .. path) end
  local s = f:read("a"); f:close()
  return pandoc.json.decode(s, false)
end

local months_de = { "Januar", "Februar", "März", "April", "Mai", "Juni", "Juli",
  "August", "September", "Oktober", "November", "Dezember" }
local months_en = { "January", "February", "March", "April", "May", "June", "July",
  "August", "September", "October", "November", "December" }

local function format_date(iso, lang)
  local y, m, d
  if iso then y, m, d = iso:match("^(%d+)-(%d+)-(%d+)$") end
  if not y then y, m, d = os.date("%Y"), os.date("%m"), os.date("%d") end
  m, d = tonumber(m), tonumber(d)
  if lang == "de" then return d .. ". " .. months_de[m] .. " " .. y end
  return d .. " " .. months_en[m] .. " " .. y
end

local function inl(text) return pandoc.MetaInlines(pandoc.Inlines(text)) end

function Pandoc(doc)
  local uid = stringify(doc.meta.uid or "")
  if uid == "" then error("Bitte -M uid=<uid> angeben") end
  local a = read_json("applications/" .. uid .. "/work/analysis.json")
  local lang = present(a.language) and a.language or "de"

  -- Blöcke ohne HTML-Kommentare
  local blocks = pandoc.Blocks({})
  for _, b in ipairs(doc.blocks) do
    if not (b.t == "RawBlock" and b.format == "html") then blocks:insert(b) end
  end

  -- Betreff
  for i, b in ipairs(blocks) do
    local s = stringify(b)
    if b.t == "Para" and s:match("^Betreff:") then
      doc.meta.subject = inl((s:gsub("^Betreff:%s*", "")))
      blocks:remove(i)
      break
    end
  end

  -- Anrede: erster Absatz, der mit Komma endet
  if blocks[1] and blocks[1].t == "Para" and stringify(blocks[1]):match(",%s*$") then
    doc.meta.opening = pandoc.MetaInlines(blocks[1].content)
    blocks:remove(1)
  end

  -- Grußformel + Name: letzter Absatz mit Zeilenumbruch
  local last = blocks[#blocks]
  if last and last.t == "Para" then
    local before, after, seen = pandoc.Inlines({}), pandoc.Inlines({}), false
    for _, el in ipairs(last.content) do
      if el.t == "LineBreak" and not seen then seen = true
      elseif seen then after:insert(el) else before:insert(el) end
    end
    if seen then
      doc.meta.closing = pandoc.MetaInlines(before)
      doc.meta["signature-name"] = pandoc.MetaInlines(after)
      blocks:remove(#blocks)
    end
  end

  -- Empfänger
  local c, p = a.company or {}, a.contact or {}
  local rec = pandoc.MetaList({})
  local org = present(c.intermediary) and c.intermediary or c.name
  -- Anschrift: 1. aus der Anzeige, 2. aus research.json (high/medium), 3. nur Ort
  local pa = nil
  local rpath = "applications/" .. uid .. "/work/research.json"
  local fh = io.open(rpath, "r")
  if fh then
    fh:close()
    local r = read_json(rpath)
    local cand = r.identity and r.identity.postal_address
    if present(cand) and (cand.confidence == "high" or cand.confidence == "medium") then pa = cand end
  end
  local use_pa = (not present(c.address)) and pa ~= nil
  if use_pa and present(pa.name) then org = pa.name end
  if present(org) then rec:insert(inl(org)) end
  if use_pa and present(pa.department) then rec:insert(inl(pa.department)) end
  if present(p.name) then
    rec:insert(inl((present(p.salutation) and (p.salutation .. " ") or "") .. p.name))
  end
  if present(c.address) then
    for line in c.address:gmatch("[^\n]+") do rec:insert(inl(line)) end
  elseif use_pa then
    rec:insert(inl(pa.street))
    rec:insert(inl(pa.postal_code .. " " .. pa.city))
    if present(pa.country) and pa.country ~= "DE" and pa.country ~= "Deutschland" then
      rec:insert(inl(string.upper(pa.country)))
    end
  elseif present(c.location) then
    rec:insert(inl(c.location))
  end
  doc.meta.recipient = rec

  local iso = doc.meta["letter-date-iso"] and stringify(doc.meta["letter-date-iso"]) or nil
  doc.meta["letter-date"] = inl(format_date(iso, lang))
  doc.meta["babel-lang"] = (lang == "de") and "ngerman" or "english"
  doc.meta.lang = lang

  doc.blocks = blocks
  return doc
end
