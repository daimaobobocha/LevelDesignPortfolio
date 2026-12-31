"""Centre of the bin bags and grass pressed down beneath them, in world cm."""
X,Y,Z=-287,1640,103

def pressed(x,y,w,h):
    d=max(abs(x-X)-94,abs(y-Y)-122)
    fade=max(0,min(1,d/72))
    return min(w,.39+1.3*fade),min(h,.085+1.5*fade)
