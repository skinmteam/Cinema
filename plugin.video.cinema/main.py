# -*- coding: utf-8 -*-
import json
import sys
import urllib.parse
import xbmc
import xbmcgui
import xbmcplugin

HANDLE = int(sys.argv[1])
BASE = sys.argv[0]

def rpc(method, params=None):
    payload = {"jsonrpc": "2.0", "method": method, "params": params or {}, "id": 1}
    raw = xbmc.executeJSONRPC(json.dumps(payload))
    return json.loads(raw).get("result", {})

def folder(label, url, icon="DefaultFolder.png"):
    item = xbmcgui.ListItem(label)
    item.setArt({"icon": icon, "thumb": icon})
    xbmcplugin.addDirectoryItem(HANDLE, url, item, True)

def list_items(kind):
    if kind == "movies":
        result = rpc("VideoLibrary.GetMovies", {"properties": ["title", "year", "thumbnail", "file"], "sort": {"method": "title"}})
        entries = result.get("movies", [])
    else:
        result = rpc("VideoLibrary.GetEpisodes", {"properties": ["title", "season", "episode", "showtitle", "thumbnail", "file"], "sort": {"method": "title"}})
        entries = result.get("episodes", [])
    for entry in entries:
        label = entry.get("title", "Sem título")
        if kind == "episodes":
            label = "%s - S%02dE%02d - %s" % (entry.get("showtitle", ""), entry.get("season", 0), entry.get("episode", 0), label)
        item = xbmcgui.ListItem(label)
        item.setArt({"thumb": entry.get("thumbnail", ""), "icon": entry.get("thumbnail", "")})
        item.setInfo("video", {"title": label, "year": entry.get("year", 0)})
        item.setProperty("IsPlayable", "true")
        xbmcplugin.addDirectoryItem(HANDLE, entry.get("file", ""), item, False)
    xbmcplugin.setContent(HANDLE, "movies" if kind == "movies" else "episodes")
    xbmcplugin.addSortMethod(HANDLE, xbmcplugin.SORT_METHOD_TITLE)
    xbmcplugin.endOfDirectory(HANDLE)

args = urllib.parse.parse_qs(urllib.parse.urlparse(BASE).query)
mode = args.get("mode", [""])[0]
if not mode:
    folder("Filmes da biblioteca", BASE + "?mode=movies", "DefaultMovies.png")
    folder("Episódios da biblioteca", BASE + "?mode=episodes", "DefaultTVShows.png")
    xbmcplugin.endOfDirectory(HANDLE)
elif mode in ("movies", "episodes"):
    list_items(mode)
