import tempfile,os
assert os.environ["DISPLAY"]==":10"
with tempfile.TemporaryDirectory() as temp:
    os.environ["XDG_DATA_HOME"]=temp
    from gui import *
    app=QApplication([])
    appearance.apply(app)
    w=Window()
    w.show()
    QTimer.singleShot(500,lambda:app.activeModalWidget().reject())
    assert not w.edit(dict(name="Test",exe="/bin/true"))
    print("Qt dialog",w.isVisible())
    w.close()
