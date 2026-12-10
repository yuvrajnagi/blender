/* SPDX-License-Identifier: GPL-2.0-or-later */
#ifndef UNICODE
#  define UNICODE
#endif
#define _UNICODE
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <strsafe.h>
#include <wchar.h>

static int show_error(const wchar_t *message)
{
  MessageBoxW(NULL, message, L"Blender Moldova", MB_OK | MB_ICONERROR);
  return 1;
}

int WINAPI wWinMain(HINSTANCE instance, HINSTANCE previous, PWSTR arguments, int show)
{
  (void)instance;
  (void)previous;
  (void)show;
  wchar_t executable[32768];
  wchar_t resources[32768];
  wchar_t directory[32768];
  DWORD length = GetModuleFileNameW(NULL, directory, ARRAYSIZE(directory));
  if (!length || length >= ARRAYSIZE(directory)) {
    return show_error(L"Windows could not find the Blender Moldova folder.");
  }
  wchar_t *separator = wcsrchr(directory, L'\\');
  if (!separator) {
    return show_error(L"Windows could not find the Blender Moldova folder.");
  }
  *separator = L'\0';

  if (FAILED(StringCchPrintfW(executable, ARRAYSIZE(executable),
                             L"%ls\\blender.exe", directory)) ||
      GetFileAttributesW(executable) == INVALID_FILE_ATTRIBUTES) {
    return show_error(L"Extract the whole ZIP, then open Moldova.exe beside blender.exe.");
  }

  length = GetEnvironmentVariableW(L"LOCALAPPDATA", resources, ARRAYSIZE(resources));
  if (length && length < ARRAYSIZE(resources) &&
      SUCCEEDED(StringCchCatW(resources, ARRAYSIZE(resources), L"\\Blender Moldova"))) {
    SetEnvironmentVariableW(L"BLENDER_USER_RESOURCES", resources);
  }

  wchar_t command[32768];
  if (FAILED(StringCchPrintfW(command, ARRAYSIZE(command),
                             L"\"%ls\" --app-template Moldova %ls", executable, arguments))) {
    return show_error(L"The file path is too long to open in Blender.");
  }

  STARTUPINFOW startup = {0};
  PROCESS_INFORMATION process = {0};
  startup.cb = sizeof(startup);
  if (!CreateProcessW(executable, command, NULL, NULL, FALSE, 0, NULL, directory,
                      &startup, &process)) {
    return show_error(L"Blender could not start. Make sure the ZIP is fully extracted.");
  }
  CloseHandle(process.hThread);
  CloseHandle(process.hProcess);
  return 0;
}
