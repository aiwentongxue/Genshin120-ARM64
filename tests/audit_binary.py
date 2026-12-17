#!/usr/bin/env python3
"""Check the actual linked release image, including dependencies and undesired APIs."""
from pathlib import Path
import re
import subprocess
import sys

reader, binary = sys.argv[1:]
report = subprocess.check_output([reader, '--file-headers', '--coff-imports', binary], text=True)
def require(condition, detail):
    if not condition:
        raise SystemExit('FAIL ' + detail)
for entry in ['Machine: IMAGE_FILE_MACHINE_ARM64 (0xAA64)',
              'Subsystem: IMAGE_SUBSYSTEM_WINDOWS_GUI', 'TimeDateStamp: 1970-01-01',
              'IMAGE_DLL_CHARACTERISTICS_DYNAMIC_BASE', 'IMAGE_DLL_CHARACTERISTICS_NX_COMPAT']:
    require(entry in report, entry)
names = set(re.findall(r'^  Name: (\S+)', report, re.M))
allowed = {'kernel32.dll', 'shell32.dll', 'bcrypt.dll', 'comdlg32.dll', 'user32.dll', 'advapi32.dll'}
require(names, 'empty DLL list')
for name in names:
    require(name.lower() in allowed or name.lower().startswith('api-ms-win-crt-'), name)
symbols = set(re.findall(r'^  Symbol: (\S+)', report, re.M))
for mandatory in ('CreateProcessW','QueryFullProcessImageNameW','RegGetValueW',
                  'WriteProcessMemory','ReadProcessMemory','VirtualQueryEx','GetOpenFileNameW',
                  'CreateFileMappingW','MapViewOfFile','BCryptFinishHash'):
    require(mandatory in symbols, mandatory)
for symbol in symbols:
    require(not re.match(r'^(CreateRemoteThread|VirtualAllocEx|VirtualProtectEx|OpenProcess$|'
                         r'SetPriorityClass|SetThreadPriority|GetAsyncKeyState|RegisterHotKey|'
                         r'SetWindowsHook|SetEnvironmentVariable|WritePrivateProfile|RegSet|'
                         r'RegCreate|RegDelete|NtWriteVirtualMemory|TerminateProcess|ShellExecute)',symbol),
            'unexpected import: ' + symbol)
raw = Path(binary).read_bytes()
for word in ['fps_config.ini', 'WINEVSYNC', 'D3DM_MAX_FPS', 'DXMT_CONFIG', 'hoyofps_config.ini',
             'game_version=', '7.2.0', '7.3.0']:
    require(all(word.encode(enc) not in raw for enc in ('utf-8','utf-16le')), 'unexpected: ' + word)
require('原神国服 120 帧解锁器'.encode('utf-16le') in raw, 'missing Chinese version resource')
require('1.1.0'.encode('utf-16le') in raw and b'Genshin120 ARM64 1.1.0' in raw, 'wrong launcher version')
require('pkg_version'.encode('utf-16le') in raw, 'missing local manifest check')
print('PASS ARM64 PE32+ GUI, ASLR, NX, version, system DLLs, no forbidden imports or settings')
print('DLLs:', ', '.join(sorted(names)))
