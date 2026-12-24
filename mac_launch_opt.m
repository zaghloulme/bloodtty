#import <objc/runtime.h>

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
