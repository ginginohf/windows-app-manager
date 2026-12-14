#define COBJMACROS
#include <windows.h>
#include <d3d9.h>
#include <stdio.h>
int main(void) {
    IDirect3D9 *api=Direct3DCreate9(D3D_SDK_VERSION);
    if(!api) return 2;
    D3DADAPTER_IDENTIFIER9 adapter;
    if(FAILED(IDirect3D9_GetAdapterIdentifier(api,0,0,&adapter))) return 3;
    puts(adapter.Description);
    HWND window=CreateWindowA("STATIC","WAM D3D9",WS_VISIBLE|WS_OVERLAPPEDWINDOW,10,10,320,240,NULL,NULL,NULL,NULL);
    D3DPRESENT_PARAMETERS params={0};
    params.Windowed=TRUE;
    params.SwapEffect=D3DSWAPEFFECT_DISCARD;
    params.hDeviceWindow=window;
    IDirect3DDevice9 *device=NULL;
    HRESULT hr=IDirect3D9_CreateDevice(api,0,D3DDEVTYPE_HAL,window,D3DCREATE_HARDWARE_VERTEXPROCESSING,&params,&device);
    if(FAILED(hr)) return 4;
    IDirect3DDevice9_Clear(device,0,NULL,D3DCLEAR_TARGET,0xff3769aa,1,0);
    hr=IDirect3DDevice9_Present(device,NULL,NULL,NULL,NULL);
    IDirect3DDevice9_Release(device);
    IDirect3D9_Release(api);
    return FAILED(hr)?5:0;
}
