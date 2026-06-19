a = Analysis(
    ['main.py'],
    # 'sdk' contains the DLL; 'template' contains your HTML/assets
    binaries=[('sdk/proRFL.dll', 'sdk')], 
    datas=[
        ('template', 'template'),
        ('version.json', '.') # Include version file for local comparison
    ],
    hiddenimports=['PyQt5', 'requests', 'platformdirs'],
    ...
)