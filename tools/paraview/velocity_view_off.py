# ParaView: the same velocity view as velocity_view.py, for the H13 FIELD-OFF run.
# GUI: View > Python Shell > Run Script, pick this file.  Batch: pvbatch.exe velocity_view_off.py --save
CASE_OVERRIDE = r"\\wsl.localhost\Ubuntu-22.04\home\sabbirdipto\thesis\cases\ou-steel\ou7b-H13enh-eta0p77-rb2-p3-exaca\case.foam"
exec(open(r"\\wsl.localhost\Ubuntu-22.04\home\sabbirdipto\thesis\tools\paraview\velocity_view.py").read())
