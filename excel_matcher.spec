# -*- mode: python ; coding: utf-8 -*-
block_cipher = None

import sys, os
_project_dir = os.path.dirname(os.path.abspath(SPECPATH))

a = Analysis(
    ['main.py'],
    pathex=[_project_dir],
    binaries=[],
    datas=[
        ('bitbug_favicon.ico', '.'),
        ('widgets\\__init__.py', 'widgets'),
        ('widgets\\step1_base.py', 'widgets'),
        ('widgets\\step2_target.py', 'widgets'),
        ('widgets\\step3_match.py', 'widgets'),
        ('core\\__init__.py', 'core'),
        ('core\\matcher.py', 'core'),
        ('dialogs\\__init__.py', 'dialogs'),
        ('dialogs\\sheet_selector.py', 'dialogs'),
    ],
    hiddenimports=[
        'openpyxl', 'pandas', 'python_calamine', 'xlrd',
        'PyQt6.QtCore', 'PyQt6.QtWidgets', 'PyQt6.QtGui', 'PyQt6.sip',
        'widgets.step1_base', 'widgets.step2_target', 'widgets.step3_match',
        'core.matcher', 'dialogs.sheet_selector',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'PyQt6.Qt3DAnimation', 'PyQt6.Qt3DCore', 'PyQt6.Qt3DExtras',
        'PyQt6.Qt3DInput', 'PyQt6.Qt3DLogic', 'PyQt6.Qt3DRender',
        'PyQt6.QtAssistant', 'PyQt6.QtBluetooth', 'PyQt6.QtCharts',
        'PyQt6.QtDataVisualization', 'PyQt6.QtDBus', 'PyQt6.QtDesigner',
        'PyQt6.QtHelp', 'PyQt6.QtHttpServer', 'PyQt6.QtLocation',
        'PyQt6.QtMultimedia', 'PyQt6.QtMultimediaWidgets', 'PyQt6.QtNetwork',
        'PyQt6.QtNfc', 'PyQt6.QtOpenGL', 'PyQt6.QtOpenGLWidgets',
        'PyQt6.QtPdf', 'PyQt6.QtPdfWidgets', 'PyQt6.QtPositioning',
        'PyQt6.QtPrintSupport', 'PyQt6.QtQml', 'PyQt6.QtQuick',
        'PyQt6.QtQuick3D', 'PyQt6.QtQuickControls2', 'PyQt6.QtQuickWidgets',
        'PyQt6.QtRemoteObjects', 'PyQt6.QtScxml', 'PyQt6.QtSensors',
        'PyQt6.QtSerialBus', 'PyQt6.QtSerialPort', 'PyQt6.QtSpatial',
        'PyQt6.QtSql', 'PyQt6.QtStateMachine', 'PyQt6.QtSvg',
        'PyQt6.QtSvgWidgets', 'PyQt6.QtTest', 'PyQt6.QtTextToSpeech',
        'PyQt6.QtWebChannel', 'PyQt6.QtWebEngineCore', 'PyQt6.QtWebEngineQuick',
        'PyQt6.QtWebEngineWidgets', 'PyQt6.QtWebSockets', 'PyQt6.QtXml',
        'PyQt6.QtXmlPatterns',
        'tkinter', 'turtle', 'idlelib', 'pydoc', 'unittest',
        'lib2to3', 'ctypes.test', 'distutils',
    ],
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='excel_matcher',
    debug=False,
    strip=False,
    upx=True,
    console=False,
    icon='bitbug_favicon.ico',
    onefile=True,
)
