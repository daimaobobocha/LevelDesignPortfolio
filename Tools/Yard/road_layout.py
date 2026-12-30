"""Front road dimensions, in centimetres. Shared by Blender and UE."""
from math import hypot, sin

SETBACK = 5000  # Road translation in +X. Only the garage drive spans the setback.
END = 4100 + SETBACK
BARRIER = ((3420 + END) / 2, -700, 103.35)
CAR = (BARRIER[0]+472, BARRIER[1]-71, 102.2)
HEADLIGHT = (-238, 66, 79)  # Negative X faces the gate. Mirror Y for the other lamp.
PASS_WIDTH = 90
PASS_FLAT = 105
PASS_BLEND = 255
WALK_LINK = 3570  # End of the clear strip parallel to the closed gate.


def half_width(x):
    taper = min(1, max(0, (x-2300)/880))
    flare = max(0, (x-END+680)/680)
    return 330 - 144*taper + 63*flare**2


def drive_width(x,side):
    """Distance from centre to this verge. +Y is left when facing the house."""
    width=half_width(x)
    if side<0:return width
    t=min(1,max(0,(PASS_FLAT+PASS_BLEND-abs(x-BARRIER[0]))/PASS_BLEND))
    # A worn, slightly meandering verge, feathered back into the wheel track.
    return width+(PASS_WIDTH+3*sin(x*.047)+4*sin(x*.023))*t*t*(3-2*t)


def merge(a,b,width):
    # Round the two inside corners of a junction without widening the straights.
    return min(a,b)-max(0,width-abs(a-b))**2/(4*width)


def walk_distance(x,y):
    # Side path sweeps out from the drive, meeting the walk at the front steps.
    branch=hypot(x-2540-10*sin((y+410)*.012),max(0,y-135,-450-y))-77
    walk=hypot(max(0,2520-x,x-4020),y-150)-80
    return merge(branch,walk,146)
