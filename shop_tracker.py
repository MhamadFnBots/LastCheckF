import json
import logging
from pathlib import Path
import threading
import time
import requests

COSMETICS_BR_URL = "https://fortnite-api.com/v2/cosmetics/br"
SHOP_URL = "https://fortnite-api.com/v2/shop"
CACHE_FILE = Path(__file__).resolve().parent / "shop_ids.json"
REFRESH_INTERVAL_SECONDS = 6 * 3600  # 6 hours

_shop_ids_cache: set[str] = set()
_lock = threading.Lock()
_updater_started = False


def _collect_shop_endpoint_ids(obj, out: set[str]) -> None:
  if isinstance(obj, dict):
    for key, val in obj.items():
      if key in ("brItems", "tracks", "instruments", "cars", "legoKits", "beans") and isinstance(val, list):
        for entry in val:
          if isinstance(entry, dict):
            cid = str(entry.get("id") or "").strip().lower()
            if cid:
              out.add(cid)
      elif isinstance(val, (dict, list)):
        _collect_shop_endpoint_ids(val, out)
  elif isinstance(obj, list):
    for item in obj:
      if isinstance(item, (dict, list)):
        _collect_shop_endpoint_ids(item, out)


def _extract_historical_shop_ids(payload: dict) -> set[str]:
  ids: set[str] = set()
  items = payload.get("data")
  if not isinstance(items, list):
    return ids

  for item in items:
    if not isinstance(item, dict):
      continue
    cid = str(item.get("id") or "").strip().lower()
    if not cid:
      continue

    # 1. Check shopHistory if present
    shop_history = item.get("shopHistory")
    if isinstance(shop_history, list) and len(shop_history) > 0:
      ids.add(cid)
      continue

    # 2. Check gameplayTags / metaTags for ItemShop source tag
    tags = []
    for field in ("gameplayTags", "metaTags"):
      val = item.get(field)
      if isinstance(val, list):
        tags.extend(str(t).lower() for t in val)

    if any("source.itemshop" in t or t == "itemshop" for t in tags):
      ids.add(cid)

  return ids


def refresh_shop_ids() -> set[str]:
  global _shop_ids_cache
  found: set[str] = set()

  # 1. Fetch all BR cosmetics and extract historical Item Shop items via tags/shopHistory
  try:
    resp = requests.get(
        COSMETICS_BR_URL,
        headers={"User-Agent": "KrdChecker/1.0"},
        timeout=45,
    )
    resp.raise_for_status()
    hist_ids = _extract_historical_shop_ids(resp.json())
    logging.info("[shop_tracker] Historical BR shop IDs found: %d", len(hist_ids))
    found |= hist_ids
  except Exception as exc:
    logging.warning("[shop_tracker] Failed to fetch BR cosmetics (%s): %s", type(exc).__name__, exc)

  # 2. Also fetch current Item Shop so brand-new shop items are always included
  try:
    resp = requests.get(
        SHOP_URL,
        headers={"User-Agent": "KrdChecker/1.0"},
        timeout=45,
    )
    resp.raise_for_status()
    live_ids: set[str] = set()
    _collect_shop_endpoint_ids(resp.json().get("data"), live_ids)
    logging.info("[shop_tracker] Live shop IDs found: %d", len(live_ids))
    found |= live_ids
  except Exception as exc:
    logging.warning("[shop_tracker] Failed to fetch live shop (%s): %s", type(exc).__name__, exc)

  if found:
    with _lock:
      _shop_ids_cache |= found
      merged = sorted(_shop_ids_cache)
    CACHE_FILE.write_text(
        json.dumps(merged, indent=2),
        encoding="utf-8",
    )
    logging.info(
        "[shop_tracker] Total accumulated shop IDs: %d -> %s",
        len(merged),
        CACHE_FILE,
    )
  else:
    logging.warning("[shop_tracker] Returned 0 shop IDs; keeping existing cache.")

  return get_shop_ids()


def _background_loop() -> None:
  while True:
    time.sleep(REFRESH_INTERVAL_SECONDS)
    refresh_shop_ids()


def start_auto_updater(force_refresh: bool = False) -> None:
  global _shop_ids_cache, _updater_started

  if CACHE_FILE.exists():
    try:
      loaded = json.loads(CACHE_FILE.read_text(encoding="utf-8"))
      if isinstance(loaded, list):
        with _lock:
          _shop_ids_cache = {
              str(x).strip().lower() for x in loaded if str(x).strip()
          }
    except Exception as exc:
      logging.warning("[shop_tracker] Could not read %s: %s", CACHE_FILE, exc)

  is_stale = (
      force_refresh
      or not CACHE_FILE.exists()
      or (time.time() - CACHE_FILE.stat().st_mtime) > REFRESH_INTERVAL_SECONDS
      or len(_shop_ids_cache) == 0
  )
  if is_stale:
    refresh_shop_ids()

  with _lock:
    already_running = _updater_started
    if not _updater_started:
      _updater_started = True

  if not already_running:
    t = threading.Thread(target=_background_loop, name="shop_tracker_loop", daemon=True)
    t.start()


def get_shop_ids() -> set[str]:
  with _lock:
    return set(_shop_ids_cache)


def is_shop_cosmetic(cosmetic_id: str) -> bool:
  if not cosmetic_id:
    return False
  return str(cosmetic_id).strip().lower() in get_shop_ids()


def count_total_and_shop(owned_ids) -> tuple[int, int]:
  shop_ids = get_shop_ids()
  unique_ids = {
      str(cid).strip().lower()
      for cid in (owned_ids or [])
      if cid and str(cid).strip()
  }
  return len(unique_ids), len(unique_ids & shop_ids)


if __name__ == "__main__":
  logging.basicConfig(level=logging.INFO)
  start_auto_updater(force_refresh=True)
  print("Shop IDs loaded:", len(get_shop_ids()), "-> File:", CACHE_FILE)