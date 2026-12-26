







#ifndef BLOOD_UI_DESKTOP_ABI_H
#define BLOOD_UI_DESKTOP_ABI_H

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

 
#define BLOOD_DESKTOP_OK              0
#define BLOOD_DESKTOP_CANCELLED       1
#define BLOOD_DESKTOP_ERR_UNSUPPORTED (-1)
#define BLOOD_DESKTOP_ERR_INVALID_URL (-2)
#define BLOOD_DESKTOP_ERR_INVALID_ARG (-3)
#define BLOOD_DESKTOP_ERR_FAILED      (-4)
#define BLOOD_DESKTOP_ERR_NO_APP      (-5)
#define BLOOD_DESKTOP_ERR_NO_BUNDLE   (-6)

 
#define BLOOD_DESKTOP_OPEN_FILES      1u
#define BLOOD_DESKTOP_OPEN_DIRS       2u
#define BLOOD_DESKTOP_OPEN_MULTI      4u

 
#define BLOOD_DESKTOP_MAX_INPUT_BYTES          ((uint64_t)1048576u)
#define BLOOD_DESKTOP_MAX_URL_BYTES            ((uint64_t)65536u)
#define BLOOD_DESKTOP_MAX_RESULT_BYTES         ((uint64_t)16777216u)
#define BLOOD_DESKTOP_MAX_CLIPBOARD_PNG_BYTES  ((uint64_t)67108864u)
#define BLOOD_DESKTOP_MAX_CLIPBOARD_TIFF_BYTES ((uint64_t)134217728u)
#define BLOOD_DESKTOP_NOTIF_CLICK_CAP          64u














int32_t blood_ui_desktop_open_files(
    const uint8_t *title, uint64_t title_len,
    const uint8_t *prompt, uint64_t prompt_len,
    const uint8_t *dir, uint64_t dir_len,
    const uint8_t *exts_nl, uint64_t exts_nl_len,
    uint32_t flags,
    uint64_t *out_token,
    uint64_t *out_len
);









int32_t blood_ui_desktop_save_file(
    const uint8_t *title, uint64_t title_len,
    const uint8_t *prompt, uint64_t prompt_len,
    const uint8_t *dir, uint64_t dir_len,
    const uint8_t *default_name, uint64_t default_name_len,
    const uint8_t *exts_nl, uint64_t exts_nl_len,
    uint64_t *out_token,
    uint64_t *out_len
);




uint64_t blood_ui_desktop_result_copy(uint64_t token, uint8_t *out, uint64_t out_cap);

 
void blood_ui_desktop_result_free(uint64_t token);




int32_t blood_ui_desktop_set_dock_badge(uint32_t has_label, const uint8_t *label, uint64_t label_len);




int32_t blood_ui_desktop_open_url(const uint8_t *url, uint64_t url_len);









int32_t blood_ui_desktop_reveal_file(const uint8_t *path, uint64_t path_len);














int32_t blood_ui_desktop_notify(
    const uint8_t *title, uint64_t title_len,
    const uint8_t *body, uint64_t body_len,
    uint32_t has_subtitle, const uint8_t *subtitle, uint64_t subtitle_len,
    uint32_t has_identifier, const uint8_t *identifier, uint64_t identifier_len
);









int32_t blood_ui_desktop_dismiss_notification(const uint8_t *identifier, uint64_t identifier_len);
















int32_t blood_ui_desktop_poll_notification_click(
    uint64_t *out_token,
    uint64_t *out_len
);










int32_t blood_ui_desktop_clipboard_read_files(
    uint64_t *out_token,
    uint64_t *out_len
);








int32_t blood_ui_desktop_clipboard_write_files(
    const uint8_t *paths_nul, uint64_t paths_nul_len
);








int32_t blood_ui_desktop_clipboard_read_png(
    uint64_t *out_token,
    uint64_t *out_len
);






int32_t blood_ui_desktop_clipboard_write_png(
    const uint8_t *png, uint64_t png_len
);

#ifdef __cplusplus
}
#endif

#endif  
