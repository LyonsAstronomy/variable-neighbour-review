"""Accept Windows Explorer file drops on the catalogue window only."""
import sys
def attach(window,receive):
    if sys.platform!='win32':return False
    import ctypes as c
    from ctypes import wintypes as w
    user,shell,ctl=c.windll.user32,c.windll.shell32,c.windll.comctl32
    window.update_idletasks()
    user.GetAncestor.argtypes=[w.HWND,w.UINT];user.GetAncestor.restype=w.HWND
    hwnd=user.GetAncestor(window.winfo_id(),2)
    args=(w.HWND,w.UINT,c.c_size_t,c.c_ssize_t)
    proc=c.WINFUNCTYPE(c.c_ssize_t,*args,c.c_size_t,c.c_size_t)
    ctl.DefSubclassProc.argtypes=args;ctl.DefSubclassProc.restype=c.c_ssize_t
    ctl.SetWindowSubclass.argtypes=[w.HWND,proc,c.c_size_t,c.c_size_t]
    ctl.RemoveWindowSubclass.argtypes=[w.HWND,proc,c.c_size_t]
    shell.DragAcceptFiles.argtypes=[w.HWND,w.BOOL]
    shell.DragQueryFileW.argtypes=[w.HANDLE,w.UINT,w.LPWSTR,w.UINT]
    shell.DragFinish.argtypes=[w.HANDLE]
    @proc
    def callback(h,msg,wp,lp,ident,ref):
        if msg==0x233:
            try:
                paths=[]
                for i in range(shell.DragQueryFileW(wp,0xffffffff,None,0)):
                    n=shell.DragQueryFileW(wp,i,None,0)
                    buf=c.create_unicode_buffer(n+1)
                    if shell.DragQueryFileW(wp,i,buf,n+1):paths.append(buf.value)
                window.after_idle(receive,paths)
            finally:shell.DragFinish(wp)
            return 0
        if msg==0x82:ctl.RemoveWindowSubclass(h,callback,ident)
        return ctl.DefSubclassProc(h,msg,wp,lp)
    if not ctl.SetWindowSubclass(hwnd,callback,404,0):return False
    window._drop_proc=callback;window._drop_hwnd=hwnd
    shell.DragAcceptFiles(hwnd,True)
    return True
