#import <Cocoa/Cocoa.h>
#import <Carbon/Carbon.h>
#import <QuickLookUI/QuickLookUI.h>
#import <objc/runtime.h>
#include <dispatch/dispatch.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

static BOOL bt_no_bool(id self, SEL _cmd) {
    (void)self;
    (void)_cmd;
    return NO;
}

static id bt_no_obs(id self, SEL _cmd, id block) {
    (void)self;
    (void)_cmd;
    (void)block;
    return nil;
}

static void bt_swz(Class c, const char *name, IMP imp) {
    if (!c) {
        return;
    }
    Method m = class_getClassMethod(c, sel_registerName(name));
    if (m) {
        method_setImplementation(m, imp);
    }
}

extern void blood_mac_set_apple_script_enabled(int enabled);
extern void blood_mac_set_shortcuts_policy(int policy);
extern uint64_t blood_mac_apple_take_text(uint64_t host, uint8_t *out, uint64_t cap);
extern void blood_mac_menu_set_secure_input(int on);

static bool g_bt_secure_owned = false;

int bt_mac_secure_input_set(int enabled) {
    if (enabled != 0) {
        if (!g_bt_secure_owned) {
            EnableSecureEventInput();
            g_bt_secure_owned = true;
        }
    } else if (g_bt_secure_owned) {
        DisableSecureEventInput();
        g_bt_secure_owned = false;
    }
    int owned = g_bt_secure_owned ? 1 : 0;
    blood_mac_menu_set_secure_input(owned);
    return owned;
}

int bt_mac_secure_input_enabled(void) {
    return IsSecureEventInputEnabled() ? 1 : 0;
}

int bt_mac_apple_set_enabled(int enabled) {
    blood_mac_set_apple_script_enabled(enabled != 0 ? 1 : 0);
    return 1;
}

int bt_mac_shortcuts_set_policy(int policy) {
    blood_mac_set_shortcuts_policy(policy);
    return 1;
}

uint64_t bt_mac_apple_take_text(uint64_t host, uint8_t *out, uint64_t cap) {
    return blood_mac_apple_take_text(host, out, cap);
}

@interface BtQuickLookDelegate : NSObject <QLPreviewPanelDataSource, QLPreviewPanelDelegate>
@property (nonatomic, strong) NSURL *url;
@end

@implementation BtQuickLookDelegate
- (NSInteger)numberOfPreviewItemsInPreviewPanel:(QLPreviewPanel *)panel {
    (void)panel;
    return self.url ? 1 : 0;
}
- (id<QLPreviewItem>)previewPanel:(QLPreviewPanel *)panel previewItemAtIndex:(NSInteger)index {
    (void)panel;
    (void)index;
    return self.url;
}
- (BOOL)previewPanel:(QLPreviewPanel *)panel handleEvent:(NSEvent *)event {
    if (event.type == NSEventTypeKeyDown && event.keyCode == 53) {
        [panel orderOut:nil];
        return YES;
    }
    return NO;
}
@end

static BtQuickLookDelegate *g_bt_ql_delegate = nil;

static void bt_quicklook_show_main(NSURL *url) {
    if (!url) {
        return;
    }
    QLPreviewPanel *panel = [QLPreviewPanel sharedPreviewPanel];
    if (!panel) {
        return;
    }
    if (!g_bt_ql_delegate) {
        g_bt_ql_delegate = [[BtQuickLookDelegate alloc] init];
    }
    if (panel.isVisible && [g_bt_ql_delegate.url isEqual:url]) {
        [panel orderOut:nil];
        return;
    }
    g_bt_ql_delegate.url = url;
    panel.dataSource = g_bt_ql_delegate;
    panel.delegate = g_bt_ql_delegate;
    panel.currentPreviewItemIndex = 0;
    [panel reloadData];
    [panel makeKeyAndOrderFront:nil];
}

int bt_mac_quicklook_show(const uint8_t *path, uint64_t len) {
    if (!path || len == 0 || len > 4096 || memchr(path, 0, (size_t)len) != NULL) {
        return 0;
    }
    @autoreleasepool {
        NSString *p = [[NSString alloc] initWithBytes:path length:(NSUInteger)len encoding:NSUTF8StringEncoding];
        if (!p || p.length == 0) {
            return 0;
        }
        if (![[NSFileManager defaultManager] fileExistsAtPath:p]) {
            return 0;
        }
        NSURL *url = [NSURL fileURLWithPath:p];
        if (!url) {
            return 0;
        }
        if ([NSThread isMainThread]) {
            bt_quicklook_show_main(url);
        } else {
            dispatch_async(dispatch_get_main_queue(), ^{
                @autoreleasepool {
                    bt_quicklook_show_main(url);
                }
            });
        }
    }
    return 1;
}

__attribute__((constructor)) static void bt_launch_init(void) {
    Class c = objc_getClass("NSWritingToolsCoordinator");
    if (c) {
        bt_swz(c, "isWritingToolsAvailable", (IMP)bt_no_bool);
        bt_swz(c, "addObserverForEnhancedSiriAvailabilityDidChangeUsingBlock:", (IMP)bt_no_obs);
        bt_swz(c, "addObserverForUserInterfaceVisibilityDidChangeUsingBlock:", (IMP)bt_no_obs);
        bt_swz(c, "isEnhancedSiriAvailable", (IMP)bt_no_bool);
        bt_swz(c, "isWritingToolsUserInterfaceVisible", (IMP)bt_no_bool);
    }
    Class campo = objc_getClass("NSCampoLightweightUIController");
    if (campo) {
        bt_swz(campo, "isEligible", (IMP)bt_no_bool);
    }
}
