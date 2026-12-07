from collections import Counter
import requests

data = (
    requests.get("https://fortnite-api.com/v2/cosmetics/br", timeout=45)
    .json()
    .get("data", [])
)

meta_counter = Counter()
intro_texts = set()
unlock_texts = set()

for item in data:
  if not isinstance(item, dict):
    continue
  for t in item.get("metaTags") or []:
    meta_counter[str(t).lower()] += 1
  intro = item.get("introduction")
  if isinstance(intro, dict):
    for k, v in intro.items():
      if v:
        intro_texts.add(f"{k}: {v}")
  elif intro:
    intro_texts.add(str(intro))
  ur = item.get("unlockRequirements")
  if ur:
    unlock_texts.add(str(ur))

print("Top metaTags:", meta_counter.most_common(20))
print("Sample introductions:", sorted(intro_texts)[:15])
print("Sample unlockRequirements:", sorted(unlock_texts)[:15])