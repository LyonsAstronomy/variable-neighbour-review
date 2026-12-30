import os,sys
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
os.environ['MPLCONFIGDIR']=str(here/'.plot-cache')
import practice
practice.run()
from app import Review,tk
window=tk.Tk()
ui=Review(window)
ui.catalogue()
if '--check' in sys.argv:
    window.update()
    assert ui.queue.w.winfo_exists()
    window.destroy()
    ui.pool.shutdown(wait=True)
    print('Campaign review opened.')
else:window.mainloop()
