"""Runs inside FreeCAD (started by export_freecad.py): builds the Terminal Dawn assembly from the BREP manifest."""
import json
import os

import FreeCAD as App
import Part

GUI = App.GuiUp
if GUI:
    import FreeCADGui as Gui

m = json.load(open(os.environ["TD_MANIFEST"]))
doc = App.newDocument("TerminalDawn")

# --- Params: the moving parts
sheet = doc.addObject("Spreadsheet::Sheet", "Params")
notes = {
    "lid_tilt": f"deg back from vertical: 0..30 open, {m['notes']['closed_tilt']} = closed for travel",
    "door_open": f"mm: 0 = bay shut / ports open, {m['notes']['door_travel']:.0f} = bay open / ports covered",
    "tailgate_angle": "deg from horizontal: 90 = stowed, 30 / 45 / 60 = pinned out for the panels",
    "leaf_b_fold": "deg: 180 = folded over leaf A (travel), 0 = unfolded (solar)",
}
sheet.set("A1", "parameter"); sheet.set("B1", "value"); sheet.set("C1", "meaning")
for i, (k, v) in enumerate(m["params"].items(), start=2):
    sheet.set(f"A{i}", k)
    sheet.set(f"B{i}", str(v))
    sheet.setAlias(f"B{i}", k)
    sheet.set(f"C{i}", notes[k])
sheet.setColumnWidth("C", 520)

# --- containers
root = doc.addObject("App::Part", "TerminalDawn")
root.Label = "Terminal Dawn"
containers = {"": root}


def container(path):
    if path in containers:
        return containers[path]
    parent_path, _, name = path.rpartition("/")
    parent = container(parent_path)
    c = doc.addObject("App::Part", name.replace(" ", "_").replace("(", "").replace(")", "")[:40] or "Group")
    c.Label = name
    parent.addObject(c)
    containers[path] = c
    return c


def drive(path, pivot, expr_angle=None, expr_x=None):
    c = container(path)
    x, y, z = pivot
    ex = expr_x or str(x)
    ang = expr_angle or "0"
    c.setExpression(".Placement", f"placement(vector({ex}; {y}; {z}); rotation(vector(1; 0; 0); {ang}))")


pv = m["pivots"]
container("Lid"); container("Tailgate"); container("Block/Door")
drive("Lid", pv["lid"], "90 - Params.lid_tilt")
drive("Tailgate", pv["tailgate"], "Params.tailgate_angle")
drive("Block/Door", [0, 0, 0], expr_x="Params.door_open")

objs = []
for it in m["items"]:
    if it["path"].startswith("Tailgate/LeafB_") and it["path"] not in containers:
        container(it["path"])
        drive(it["path"], pv["leaf_b"], "Params.leaf_b_fold")
    c = container(it["path"])
    s = Part.Shape()
    s.read(it["file"])
    o = doc.addObject("Part::Feature", it["name"])
    o.Shape = s
    c.addObject(o)
    objs.append((o, it))

for path, c in containers.items():
    if "(hidden)" in path:
        c.Visibility = False

doc.recompute()

if GUI:
    def rgb(h):
        h = h.lstrip("#")
        return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))

    for o, it in objs:
        vo = o.ViewObject
        vo.ShapeColor = rgb(it["colour"])
        if it["ref"]:
            vo.Transparency = 15
    for path, c in containers.items():
        if "(hidden)" in path:
            c.ViewObject.Visibility = False
    v = Gui.activeDocument().activeView()
    v.viewIsometric()
    Gui.SendMsgToActiveView("ViewFit")

doc.saveAs(m["out"])
print("saved", m["out"])
if GUI:
    os._exit(0)
