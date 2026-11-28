# FSR 402 puck: small dome glued over the sensor's active area to focus fingertip force.
# Run with FreeCAD 1.1:  freecadcmd fsr_puck.py  -> ../stl/fsr_puck.stl (flat side down)
import os
import Part, Mesh
from FreeCAD import Vector as V

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "stl", "fsr_puck.stl")

D, H = 8.0, 1.5                        # diameter, dome height
R = ((D / 2) ** 2 + H ** 2) / (2 * H)  # sphere radius
puck = Part.makeSphere(R, V(0, 0, H - R)).common(Part.makeCylinder(D / 2 + 1, H + 1))
assert puck.isValid() and abs(puck.BoundBox.ZLength - H) < 1e-6 and abs(puck.BoundBox.XLength - D) < 1e-3
Mesh.Mesh(puck.tessellate(0.01)).write(OUT)
print("fsr_puck.stl: %.1f x %.1f mm dome" % (D, H))
