"""Download server jars and plugins from their official APIs and verify hashes.

Servers: Paper and Folia (PaperMC Fill API v3), Purpur (Purpur API v2),
Leaf (its GitHub releases). Spigot is built with BuildTools by the workflow.
Plugins: Modrinth API v2 (Chunky, ViaVersion).

Standard library only.
"""
import hashlib
import json
import os
import urllib.error
import urllib.request

UA = "minecraft-server-optimization-bench/1.0 (+https://github.com/Claniel/minecraft-server-optimization)"
FILL = "https://fill.papermc.io/v3/projects"
PURPUR = "https://api.purpurmc.org/v2/purpur"
MODRINTH = "https://api.modrinth.com/v2"


def get_json(url):
    headers = {"User-Agent": UA, "Accept": "application/json"}
    if url.startswith("https://api.github.com/") and os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.load(resp)


def fetch(url, dest, sha256=None, sha512=None, md5=None):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    h256, h512, hmd5 = hashlib.sha256(), hashlib.sha512(), hashlib.md5()
    tmp = dest + ".part"
    with urllib.request.urlopen(req, timeout=300) as resp, open(tmp, "wb") as out:
        while True:
            block = resp.read(1 << 16)
            if not block:
                break
            out.write(block)
            h256.update(block)
            h512.update(block)
            hmd5.update(block)
    for want, h, name in ((sha256, h256, "sha256"), (sha512, h512, "sha512"), (md5, hmd5, "md5")):
        if want and h.hexdigest() != want.lower():
            os.remove(tmp)
            raise SystemExit(f"{name} mismatch for {url}")
    os.replace(tmp, dest)
    return dest


def fill_versions(project):
    data = get_json(f"{FILL}/{project}")
    out = []
    for group in data["versions"].values():
        out.extend(group)
    return out


def fill_server(project, version, dest_dir):
    """Download Paper or Folia. version may be 'latest-stable'. Returns metadata."""
    candidates = fill_versions(project) if version == "latest-stable" else [version]
    for ver in candidates:
        builds = get_json(f"{FILL}/{project}/versions/{ver}/builds")
        stable = [b for b in builds if b.get("channel") == "STABLE"]
        pick = stable[0] if stable else (builds[0] if version != "latest-stable" else None)
        if not pick:
            continue
        info = get_json(f"{FILL}/{project}/versions/{ver}")["version"]
        dl = pick["downloads"]["server:default"]
        fetch(dl["url"], os.path.join(dest_dir, "server.jar"), sha256=dl["checksums"]["sha256"])
        return {
            "software": project,
            "version": ver,
            "build": pick["id"],
            "channel": pick.get("channel"),
            "java_minimum": info["java"]["version"]["minimum"],
            "recommended_flags": info["java"]["flags"]["recommended"],
            "support": info.get("support", {}).get("status"),
        }
    raise SystemExit(f"no stable {project} build found")


def purpur_server(version, dest_dir):
    if version == "latest-stable":
        version = get_json(PURPUR)["versions"][-1]
    data = get_json(f"{PURPUR}/{version}")
    build = data["builds"]["latest"]
    meta = get_json(f"{PURPUR}/{version}/{build}")
    fetch(f"{PURPUR}/{version}/{build}/download", os.path.join(dest_dir, "server.jar"), md5=meta.get("md5"))
    return {"software": "purpur", "version": version, "build": build, "channel": meta.get("result")}


def leaf_server(version, dest_dir):
    """Leaf publishes server jars as GitHub release assets named leaf-<mc>-<build>.jar."""
    releases = get_json("https://api.github.com/repos/Winds-Studio/Leaf/releases?per_page=30")
    for rel in releases:
        if rel.get("draft"):
            continue
        for asset in rel.get("assets", []):
            name = asset["name"]
            if name.startswith(f"leaf-{version}-") and name.endswith(".jar"):
                digest = (asset.get("digest") or "").removeprefix("sha256:") or None
                fetch(asset["browser_download_url"], os.path.join(dest_dir, "server.jar"), sha256=digest)
                return {"software": "leaf", "version": version, "build": name[len(f"leaf-{version}-"):-4],
                        "channel": "prerelease" if rel.get("prerelease") else "release"}
    raise SystemExit(f"no Leaf release asset for {version}")


def modrinth_plugin(slug, mc_version, dest_dir, loaders=("paper", "bukkit", "spigot")):
    """Newest release (else beta) of a Modrinth project for this Minecraft version."""
    loaders_q = urllib.request.quote(json.dumps(list(loaders)))
    gv = urllib.request.quote(json.dumps([mc_version]))
    versions = get_json(f"{MODRINTH}/project/{slug}/version?loaders={loaders_q}&game_versions={gv}")
    if not versions:
        raise SystemExit(f"{slug}: no Modrinth version for {mc_version}")
    versions.sort(key=lambda v: (v["version_type"] != "release", v["date_published"]), reverse=False)
    releases = [v for v in versions if v["version_type"] == "release"]
    pool = releases or versions
    pick = max(pool, key=lambda v: v["date_published"])
    f = next((x for x in pick["files"] if x.get("primary")), pick["files"][0])
    dest = os.path.join(dest_dir, f["filename"])
    fetch(f["url"], dest, sha512=f["hashes"].get("sha512"))
    return {"plugin": slug, "version": pick["version_number"], "file": f["filename"]}
