@echo off
set EXE=C:\Program Files\Prusa3D\PrusaSlicer\prusa-slicer.exe
set D=C:\Users\Pongo\AppData\Roaming\PrusaSlicer
"%EXE%" --slice --load "%D%\printer\Iguana 800 ZCCAD.ini" --load "%D%\filament\Iguana PLA ZCCAD.ini" --load "%D%\print\0.30mm ZCCAD Native.ini" --output "C:\Users\Pongo\Downloads\SIGN_Complete\gcode_out\out_s_prusa\SIGN_S_test.gcode" "C:\Users\Pongo\Downloads\SIGN_Complete\gcode_out\models\SIGN_S_test.stl"
