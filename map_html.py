import json
from config import BAIDU_MAP_AK
from data import CITY_COORDS, CITY_LANDMARKS


def generate_map_html(city: str, focus_name: str = None, focus_lat: float = None, focus_lng: float = None) -> str:
    if city not in CITY_COORDS:
        lat, lng = 39.9042, 116.4074
    else:
        lat, lng = CITY_COORDS[city]

    landmarks = CITY_LANDMARKS.get(city, [])
    focus_json = (
        json.dumps({"name": focus_name, "lat": focus_lat, "lng": focus_lng})
        if focus_name
        else "null"
    )

    return f'''<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<script src="https://api.map.baidu.com/api?v=3.0&ak={BAIDU_MAP_AK}"></script>
<style>
* {{ margin: 0; padding: 0; }}
html, body {{ width: 100%; height: 100%; overflow: hidden; }}
#map {{ width: 100%; height: 100%; }}
.top-bar {{ position: absolute; top: 10px; left: 10px; right: 10px; z-index: 999; display: flex; gap: 6px; flex-wrap: wrap; }}
.top-bar input {{ flex: 1; min-width: 120px; padding: 6px 10px; border: 2px solid #3498DB; border-radius: 6px; font-size: 13px; outline: none; }}
.top-bar button {{ padding: 6px 12px; background: #3498DB; color: #fff; border: none; border-radius: 6px; cursor: pointer; font-size: 12px; white-space: nowrap; }}
.top-bar button:hover {{ background: #2980B9; }}
.top-bar .btn-food {{ background: #E67E22; }}
.top-bar .btn-food:hover {{ background: #D35400; }}
.top-bar .btn-hotel {{ background: #27AE60; }}
.top-bar .btn-hotel:hover {{ background: #219A52; }}
.back-btn {{ position: absolute; bottom: 60px; right: 10px; z-index: 999; background: #fff; padding: 6px 14px; border-radius: 20px; box-shadow: 0 2px 8px rgba(0,0,0,.2); font-size: 12px; cursor: pointer; border: none; }}
.legend {{ position: absolute; bottom: 20px; right: 10px; z-index: 999; background: rgba(255,255,255,0.9); padding: 6px 10px; border-radius: 6px; box-shadow: 0 1px 4px rgba(0,0,0,.15); font-size: 11px; }}
</style>
</head>
<body>
<div id="map"></div>
<div class="top-bar">
  <input id="kw" placeholder="搜索地点..." onkeydown="if(event.key==='Enter')doSearch()">
  <button onclick="doSearch()">搜索</button>
  <button class="btn-food" onclick="searchType('美食')">美食</button>
  <button class="btn-hotel" onclick="searchType('酒店')">酒店</button>
</div>
<div class="back-btn" onclick="resetView()">🔄 全景</div>
<div class="legend">🔴 景点 | 📍 市中心</div>

<script>
(function() {{
  try {{
    var clat = {lat}, clng = {lng};
    var cityName = "{city}";
    var cityCenter = new BMap.Point(clng, clat);
    var cityZoom = 13;
    var focusInfo = {focus_json};
    var landmarkData = {json.dumps([{"name": n, "lat": a, "lng": o} for n, a, o in landmarks], ensure_ascii=False)};

    var map = new BMap.Map("map", {{ enableMapClick: false }});
    map.centerAndZoom(cityCenter, cityZoom);
    map.enableScrollWheelZoom(true);
    map.addControl(new BMap.NavigationControl());
    map.addControl(new BMap.MapTypeControl());

    var landmarkMarkers = [];

    var cityIcon = new BMap.Icon(
      "data:image/svg+xml," + encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10" fill="#E74C3C" stroke="#fff" stroke-width="2"/><text x="12" y="16" text-anchor="middle" fill="#fff" font-size="12">★</text></svg>'),
      new BMap.Size(24, 24)
    );
    var cm = new BMap.Marker(cityCenter, {{ icon: cityIcon }});
    map.addOverlay(cm);
    var cl = new BMap.Label(cityName, {{ position: cityCenter, offset: new BMap.Size(15, -15) }});
    cl.setStyle({{ color: "#E74C3C", fontSize: "13px", fontWeight: "bold", border: "none", background: "rgba(255,255,255,0.85)", padding: "1px 6px", borderRadius: "3px" }});
    map.addOverlay(cl);

    function addLandmarkMarker(name, lat, lng) {{
      var pt = new BMap.Point(lng, lat);
      var mk = new BMap.Marker(pt);
      map.addOverlay(mk);
      landmarkMarkers.push({{ marker: mk, name: name, point: pt }});
      var infoHtml = '<div style="font-size:13px;line-height:1.8;min-width:140px;">'
        + '<b style="font-size:14px;">' + name + '</b><br>'
        + '<a href="https://map.baidu.com/@' + lng + ',' + lat + ',17z" target="_blank" style="color:#3498DB;">📍 精确定位</a><br>'
        + '<a href="https://map.baidu.com/search/' + encodeURIComponent(cityName + name) + '" target="_blank" style="color:#3498DB;">🔍 搜索周边</a>'
        + '</div>';
      var iw = new BMap.InfoWindow(infoHtml, {{ width: 180 }});
      mk.addEventListener("click", function() {{ this.openInfoWindow(iw); }});
      return mk;
    }}

    landmarkData.forEach(function(lm) {{
      addLandmarkMarker(lm.name, lm.lat, lm.lng);
    }});

    if (focusInfo) {{
      map.centerAndZoom(new BMap.Point(focusInfo.lng, focusInfo.lat), 16);
      setTimeout(function() {{
        for (var i = 0; i < landmarkMarkers.length; i++) {{
          if (landmarkMarkers[i].name === focusInfo.name) {{
            var p = landmarkMarkers[i].point;
            map.centerAndZoom(p, 16);
            landmarkMarkers[i].marker.click();
            break;
          }}
        }}
      }}, 800);
    }}

    function resetView() {{ map.centerAndZoom(cityCenter, cityZoom); }}

    function doSearch() {{
      var kw = document.getElementById("kw").value.trim();
      if (!kw) {{ alert("请输入关键词"); return; }}
      searchByKeyword(kw);
    }}

    function searchType(type) {{
      searchByKeyword(cityName + type);
    }}

    function searchByKeyword(kw) {{
      var ls = new BMap.LocalSearch(map, {{
        onSearchComplete: function(results) {{
          if (results && results.getNumPois && results.getNumPois() > 0) {{
            var container = document.createElement("div");
            container.style.cssText = "max-height:300px;overflow-y:auto;font-size:12px;";
            for (var i = 0; i < Math.min(results.getNumPois(), 15); i++) {{
              var p = results.getPoi(i);
              var div = document.createElement("div");
              div.style.cssText = "padding:4px 0;border-bottom:1px solid #eee;cursor:pointer;";
              div.innerHTML = "<b>" + (i+1) + ". " + p.title + "</b><br><span style='color:#666'>" + (p.address || "") + "</span>";
              div.onclick = (function(point, title, addr) {{
                return function() {{
                  map.centerAndZoom(point, 17);
                  var m = new BMap.Marker(point);
                  map.addOverlay(m);
                  m.openInfoWindow(new BMap.InfoWindow("<b>" + title + "</b><br>" + (addr||""), {{width:200}}));
                }};
              }})(p.point, p.title, p.address);
              container.appendChild(div);
            }}
            var iw = new BMap.InfoWindow(container, {{ width: 280, title: "搜索结果" }});
            map.centerAndZoom(results.getPoi(0).point, 14);
            map.openInfoWindow(iw, results.getPoi(0).point);
          }} else {{
            alert("未找到结果，请换个关键词试试");
          }}
        }}
      }});
      ls.search(kw);
    }}

    window.resetView = resetView;
    window.doSearch = doSearch;
    window.searchType = searchType;

    console.log("地图已加载，景点数:", landmarkMarkers.length);
  }} catch(e) {{
    document.getElementById("map").innerHTML = "<p style='color:red;padding:20px;'>地图加载失败: " + e.message + "</p>";
    console.error(e);
  }}
}})();
</script>
</body>
</html>'''
