"""
Smoke test — hits every live API endpoint and reports status.
Run with the Flask server up: python backend/scripts/smoke_test.py
"""
import sys
import json
import urllib.request
import urllib.error

BASE = "http://localhost:5000"
PASS = []
FAIL = []
TIMEOUT = 8  # seconds per request


def request_json(method, path, payload=None, expect=200):
    url = BASE + path
    data = json.dumps(payload).encode() if payload is not None else None
    headers = {"Content-Type": "application/json"} if data else {}
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        r = urllib.request.urlopen(req, timeout=TIMEOUT)
        code = r.status
        body = json.loads(r.read())
    except urllib.error.HTTPError as e:
        code = e.code
        try:
            body = json.loads(e.read())
        except Exception:
            body = {}
    except Exception as e:
        FAIL.append(f"  ✗ {method} {path} → NETWORK ERROR: {e}")
        return None, None
    symbol = "✓" if code == expect else "✗"
    line = f"  {symbol} {method} {path} → {code} (expected {expect})"
    if code == expect:
        PASS.append(line)
    else:
        FAIL.append(line)
    return code, body


def get(path, expect=200):
    return request_json("GET", path, expect=expect)

def post(path, payload, expect=200):
    return request_json("POST", path, payload, expect=expect)

def put(path, payload, expect=200):
    return request_json("PUT", path, payload, expect=expect)

def delete(path, payload=None, expect=200):
    return request_json("DELETE", path, payload, expect=expect)


print("=" * 60)
print("CareerPath API Smoke Test")
print("=" * 60)

print("\n[Resume]")
get("/api/resume/999", expect=404)

print("\n[Profile]")
get("/api/profile/999", expect=404)
post("/api/profile/extract", {"resume_id": 999}, expect=404)
post("/api/profile/extract", {}, expect=400)

print("\n[Career]")
get("/api/career/recommendations/999", expect=404)
post("/api/career/select", {}, expect=400)
post("/api/career/select", {"profile_id": 1}, expect=400)

print("\n[Match]")
get("/api/match/999/1", expect=404)
get("/api/match/1/999", expect=404)

print("\n[Jobs — all listings]")
code, body = get("/api/jobs", expect=200)
if body:
    n = len(body.get("listings", []))
    print(f"    listings returned: {n}")
    print(f"    source_status entries: {len(body.get('source_status', []))}")

print("\n[Jobs — city filter]")
get("/api/jobs?city=Bengaluru", expect=200)
get("/api/jobs?work_mode=Remote", expect=200)
get("/api/jobs?city=Mars", expect=400)   # invalid city

print("\n[Evidence]")
get("/api/evidence/skill/999", expect=404)

# get a real skill_id if any exist
code, skills_resp = get("/api/jobs", expect=200)
print("\n[Pulse — 404 for missing role]")
get("/api/pulse/999", expect=404)

# get real role_id
print("\n[Pulse — real role]")
code, jobs_body = get("/api/jobs", expect=200)
roles = (jobs_body or {}).get("filters", {}).get("roles", [])
if roles:
    rid = roles[0]["role_id"]
    code, pbody = get(f"/api/pulse/{rid}", expect=200)
    if pbody:
        print(f"    new_postings_24h: {pbody.get('new_postings_24h')}")
        print(f"    active_openings: {pbody.get('active_openings')}")
        print(f"    layoff_notice: {pbody.get('layoff_notice')}")

print("\n[Roadmap — 404 for missing profile/role]")
get("/api/roadmap/999/1", expect=404)
get("/api/roadmap/1/999", expect=404)

print("\n[Guidance — 404 for missing profile]")
get("/api/guidance/templates/999", expect=404)

print("\n[Data deletion — wrong token → 400]")
delete("/api/data/999", {"confirmation_token": "WRONG"}, expect=400)

print("\n[Data deletion — no profile → 404]")
delete("/api/data/999999", {"confirmation_token": "DELETE_MY_DATA"}, expect=404)

print("\n" + "=" * 60)
print(f"Results: {len(PASS)} passed, {len(FAIL)} failed")
print("=" * 60)
for line in PASS:
    print(line)
if FAIL:
    print("\nFAILURES:")
    for line in FAIL:
        print(line)

sys.exit(0 if not FAIL else 1)
