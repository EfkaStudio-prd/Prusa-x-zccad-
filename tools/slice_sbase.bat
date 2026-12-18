@echo off
set EXE=C:\Program Files\Prusa3D\PrusaSlicer\prusa-slicer.exe
set D=C:\Users\Pongo\AppData\Roaming\PrusaSlicer
set J=C:\Users\Pongo\Downloads\SIGN_Complete\gcode_out
"%EXE%" --slice --load "%D%\printer\Iguana 800 ZCCAD.ini" --load "%D%\filament\Iguana PLA ZCCAD.ini" --load "%D%\print\0.30mm ZCCAD Native.ini" --output "%J%\out_s_base\SIGN_S_Base.gcode" "%J%\models\SIGN_S_Base_plate.stl"
