-- uj-lap.lua – a programokat indító hivatkozások új böngészőlapon nyílnak meg.
--
-- A Colab-, Binder-, notebook-, Python-forrás-, alkalmazás- és GitHub-forráshivatkozások,
-- valamint minden más webhelyre mutató hivatkozás target="_blank" rel="noopener"
-- attribútumot kap, így az olvasó kipróbálhatja a kódot, és közben az eredeti lapon
-- tovább olvashatja a könyvet. A köteten belüli (relatív) hivatkozások ugyanazon a lapon
-- maradnak; a navigációs sáv és a lábléc nem a szövegtörzs része, ezért ott sem változik semmi. Csak HTML-kimenetre hat.

local SOROZAT = "complexsystemsintelligence.github.io"

local PROGRAM = {
  "colab%.research%.google%.com", "mybinder%.org", "jupyterlite",
  "%.ipynb$", "%.ipynb[?#]", "%.py$", "%.py[?#]", "/_downloads/",
  "^apps/", "/apps/", "^alkalmazasok/", "/alkalmazasok/",
  "^notebooks/", "/notebooks/", "^notebookok/", "/notebookok/",
  "github%.com/[^/]+/[^/]+/blob/", "github%.com/[^/]+/[^/]+/tree/", "github%.com/[^/]+/[^/]+/raw/",
  "%.pdf$", "%.pdf[?#]", "%.pptx$", "%.epub$", "%.zip$",
  "/oktatas/tesztek/", "^oktatas/tesztek/", "/oktatas/diasorok/",
}

local function uj_lapon(href)
  if href == nil or href == "" or href:sub(1, 1) == "#" or href:match("^mailto:") then
    return false
  end
  local kis = href:lower()
  for _, minta in ipairs(PROGRAM) do
    if kis:find(minta) then return true end
  end
  local gazda = kis:match("^https?://([^/?#]+)")
  -- a sorozaton belül a másik kötetre vagy az órai anyagokra mutató (abszolút) hivatkozás is
  -- új lapon nyílik, így az olvasó nem veszíti el a helyét; a kötet saját lapjai relatívak
  return gazda ~= nil
end

function Link(el)
  if not FORMAT:match("html") then return nil end
  if el.attributes["target"] == nil and uj_lapon(el.target) then
    el.attributes["target"] = "_blank"
    local rel = el.attributes["rel"]
    if rel == nil or rel == "" then
      el.attributes["rel"] = "noopener"
    elseif not rel:find("noopener") then
      el.attributes["rel"] = rel .. " noopener"
    end
    return el
  end
  return nil
end
