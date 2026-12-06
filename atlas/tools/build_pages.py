"""Render the English (index.html) and Chinese (zh/index.html) pages from template.html."""
import json, os
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T_EN = """{
 guide:'How to read: classify the data, node content, layout, marks and coverage separately. The same figure may illustrate several features; each example explains the selected viewpoint. Parent rows collect the examples of their subtypes.', focus:'What to look at here:', boundary:'Distinguish from:', shared:'Shared example: the same figure is used for different observations.', other:'Viewpoints (current highlighted):', new:'new', hConcept:'Concept', hDim:'Dimension', hCode:'Coding', sources:'Sources', showAll:'Show all', check:'Check:', also:'Also coded as', open:'Open original ↗',
 close:'Close', viewer:'Image viewer', closeViewer:'Close viewer', prev:'Previous image', next:'Next image', emptyNone:'No example coded yet.',
 nEx:n => n + ' examples',
 emptyFiltered:n => `No examples in the selected sources. Clear the source filter to see the ${n} others.`,
 includes:k => ' Includes ' + k.join(', ') + '.',
 count:(n, i, f) => `${n} examples · ${i} images${f ? ' · filtered' : ''}`,
 enlarge:(j, t) => `Enlarge image ${j} of ${t}`, alt:(t, j) => `${t}, image ${j}`, imgOf:(i, n) => `image ${i} of ${n}`
}"""
T_ZH = """{
 guide:'阅读方法：数据、节点内容、布局、标注和覆盖程度分别判断。同一张图可以说明多个特征；每个例子会注明当前观察角度。父项汇总其子项的例子。', focus:'在这里看什么：', boundary:'区分说明：', shared:'共用例子：同一张图用于说明不同特征。', other:'图中观察角度（高亮为当前）：', new:'新增', hConcept:'概念', hDim:'维度', hCode:'编码', sources:'来源', showAll:'显示全部', check:'核对：', also:'同时编码为', open:'查看原文 ↗',
 close:'关闭', viewer:'图片查看', closeViewer:'关闭图片', prev:'上一张', next:'下一张', emptyNone:'还没有编码到例子。',
 nEx:n => n + ' 个例子',
 emptyFiltered:n => `所选来源里没有例子。清除来源筛选可以看到另外 ${n} 个。`,
 includes:k => ' 包括' + k.join('、') + '。',
 count:(n, i, f) => `${n} 个例子 · ${i} 张图${f ? ' · 已筛选' : ''}`,
 enlarge:(j, t) => `放大 ${t} 的第 ${j} 张图`, alt:(t, j) => `${t}，第 ${j} 张图`, imgOf:(i, n) => `第 ${i} / ${n} 张`
}"""
PAGES = [
 dict(out="index.html", data="data.json", T=T_EN, title="Recursion Diagram Atlas", langhref="zh/index.html", langcode="zh", langlabel="中文", taxhref="taxonomy/?lang=en", taxlabel="Taxonomy of Recursion →",
      filter="Filter by source", lang="en"),
 dict(out="zh/index.html", data="data_zh.json", T=T_ZH, title="递归图示图谱", langhref="../", langcode="en", langlabel="English", showlang=True, taxhref="../taxonomy/?lang=zh", taxlabel="递归分类 →",
      filter="按来源筛选", lang="zh-CN"),
]
t = open(os.path.join(HERE, "tools", "template.html")).read()
defs = open(os.path.join(HERE, "tools", "defs.svg")).read()
for p in PAGES:
    d = open(os.path.join(HERE, p["data"])).read().replace("</", "<\\/")
    html = (t.replace("__DATA__", d).replace("__T__", p["T"]).replace("__DEFS__", defs).replace("__TITLE__", p["title"])
             .replace("__LANGHREF__", p["langhref"]).replace("__LANGCODE__", p["langcode"]).replace("__LANGLABEL__", p["langlabel"]).replace("__TAXHREF__", p["taxhref"]).replace("__TAXLABEL__", p["taxlabel"])
             .replace("__FILTERLABEL__", p["filter"]))
    if not p.get("showlang"):
        html = html.replace('<a class="lang" href="%s" hreflang="%s">%s</a>' % (p["langhref"], p["langcode"], p["langlabel"]), '<a class="lang" hidden></a>')
    os.makedirs(os.path.dirname(os.path.join(HERE, p["out"])) or HERE, exist_ok=True)
    open(os.path.join(HERE, p["out"]), "w").write(html)
    # standalone copy for the repo (own doctype + head)
    i = html.index("<div hidden>")
    head = f'<!doctype html>\n<html lang="{p["lang"]}">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n<style>:root{{color-scheme:light;padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}}body{{margin:0;font:14px system-ui,sans-serif}}img{{max-width:100%}}[hidden]{{display:none!important}}</style>\n'
    sa = os.path.join(HERE, "standalone", p["out"]); os.makedirs(os.path.dirname(sa), exist_ok=True)
    standalone = head + html[:i] + "</head>\n<body>\n" + html[i:] + "\n</body>\n</html>\n"
    open(sa, "w").write(standalone)
    open(os.path.join(HERE, p["out"]), "w").write(standalone)
print("built")
