from simulation.controller import path


def shape(a,j,mode):
    # One-based tick. Only the initial pickup changes.
    if mode in ("ramp300","ramp240"):
        n=int(mode[4:])
        if 830-n<j<=830:
            t=(j-830+n)/n
            a[5:]=.023-.009*t*t*(3-2*t)
    elif mode=="stage" and 531<=j<=830:
        if j<=650:
            t=(j-530)/120
            a[5:]=.023-.005*t*t*(3-2*t)
        else:
            t=(j-650)/180
            a[5:]=.018-.004*t*t*(3-2*t)
    elif mode=="staged-v1" and 476<=j<=830:
        if j<=600:
            t=(j-475)/125
            a[5:]=.023-.005*t*t*(3-2*t)
        else:
            t=(j-600)/230
            a[5:]=.018-.004*t*t*(3-2*t)
    return a
