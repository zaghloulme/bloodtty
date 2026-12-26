


#ifndef BLOOD_UI_DESKTOP_MAC_TEST_HOOKS_H
#define BLOOD_UI_DESKTOP_MAC_TEST_HOOKS_H

#ifdef BLOOD_UI_DESKTOP_TESTING

#import <Foundation/Foundation.h>
#include <stdint.h>

 
void blood_ui_desktop_test_set_notification_center(id _Nullable center);
 
void blood_ui_desktop_test_set_has_bundle(int state);
 
void blood_ui_desktop_test_set_has_app(int state);
 
void blood_ui_desktop_test_set_delegate_install_timeout_ns(int64_t timeout_ns);
 
uint64_t blood_ui_desktop_test_delegate_install_dispatches(void);
 
void blood_ui_desktop_test_set_pasteboard(id _Nullable pasteboard);
 
void blood_ui_desktop_test_set_url_opener(BOOL (^ _Nullable opener)(NSURL * _Nonnull url));
 
void blood_ui_desktop_test_set_file_revealer(void (^ _Nullable revealer)(NSURL * _Nonnull url));



void blood_ui_desktop_test_reset(void);

#endif  

#endif  
