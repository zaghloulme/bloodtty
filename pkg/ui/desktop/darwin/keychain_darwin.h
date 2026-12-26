





#pragma once

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

 
#define BLOOD_UI_CRED_OK                   0
#define BLOOD_UI_CRED_ERR_NOT_FOUND        (-1)
#define BLOOD_UI_CRED_ERR_ACCESS_DENIED    (-2)
#define BLOOD_UI_CRED_ERR_INVALID_KEY      (-3)
#define BLOOD_UI_CRED_ERR_INVALID_SECRET   (-4)
#define BLOOD_UI_CRED_ERR_BUFFER_TOO_SMALL (-5)
#define BLOOD_UI_CRED_ERR_FAILED           (-6)

 
#define BLOOD_UI_CRED_MAX_KEY_BYTES    256u
#define BLOOD_UI_CRED_MAX_SECRET_BYTES 65536u








int32_t blood_ui_desktop_cred_get(
    const uint8_t *svc, uint64_t svc_len,
    const uint8_t *acct, uint64_t acct_len,
    uint8_t *out, uint64_t out_cap,
    uint64_t *out_len
);

 
int32_t blood_ui_desktop_cred_set(
    const uint8_t *svc, uint64_t svc_len,
    const uint8_t *acct, uint64_t acct_len,
    const uint8_t *secret, uint64_t secret_len
);

 
int32_t blood_ui_desktop_cred_delete(
    const uint8_t *svc, uint64_t svc_len,
    const uint8_t *acct, uint64_t acct_len
);

#ifdef __cplusplus
}
#endif
