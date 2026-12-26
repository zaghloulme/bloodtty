#pragma once


static const char ui_shaders_msl[] = {
#embed "ui_types.metal.inc" suffix(,)
#embed "shaders.metal.inc" suffix(,)
    0
};
