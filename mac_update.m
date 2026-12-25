#import <AppKit/AppKit.h>
#import <Foundation/Foundation.h>
#include <dlfcn.h>

/* Sparkle 2 is loaded at runtime from Contents/Frameworks when bundled. */
@interface SPUUpdater : NSObject
- (void)checkForUpdatesInBackground;
@end

@interface SPUStandardUpdaterController : NSObject
- (instancetype)initWithUpdaterDelegate:(id)updaterDelegate
                     userDriverDelegate:(id)userDriverDelegate
                       startingUpdater:(BOOL)startingUpdater;
- (void)checkForUpdates:(id)sender;
@property (nonatomic, readonly) SPUUpdater *updater;
@end

static SPUStandardUpdaterController *g_bt_sparkle_controller = nil;
static bool g_bt_sparkle_checked = false;
static bool g_bt_sparkle_loaded = false;

static bool bt_sparkle_available(void) {
    if (g_bt_sparkle_checked) return g_bt_sparkle_loaded;
    g_bt_sparkle_checked = true;
    NSString *fw_path = [[[NSBundle mainBundle] privateFrameworksPath] stringByAppendingPathComponent:@"Sparkle.framework"];
    if (fw_path.length == 0) {
        fw_path = [[[NSBundle mainBundle] bundlePath] stringByAppendingPathComponent:@"Contents/Frameworks/Sparkle.framework"];
    }
    if ([[NSFileManager defaultManager] fileExistsAtPath:fw_path]) {
        (void)dlopen([fw_path fileSystemRepresentation], RTLD_NOW | RTLD_GLOBAL);
        g_bt_sparkle_loaded = NSClassFromString(@"SPUStandardUpdaterController") != Nil;
    }
    return g_bt_sparkle_loaded;
}

static SPUStandardUpdaterController *bt_sparkle_controller(void) {
    if (!bt_sparkle_available()) return nil;
    if (g_bt_sparkle_controller == nil) {
        Class cls = NSClassFromString(@"SPUStandardUpdaterController");
        if (cls == Nil) return nil;
        g_bt_sparkle_controller = [(SPUStandardUpdaterController *)[cls alloc]
            initWithUpdaterDelegate:nil
                 userDriverDelegate:nil
                   startingUpdater:YES];
    }
    return g_bt_sparkle_controller;
}

static NSString *bt_local_name(NSString *name) {
    NSRange range = [name rangeOfString:@":"];
    return range.location == NSNotFound ? name : [name substringFromIndex:range.location + 1];
}

static int bt_version_compare(NSString *lhs, NSString *rhs) {
    if (lhs.length == 0 && rhs.length == 0) return 0;
    if (lhs.length == 0) return -1;
    if (rhs.length == 0) return 1;
    NSCharacterSet *sep = [NSCharacterSet characterSetWithCharactersInString:@".-_+ "];
    NSArray<NSString *> *a = [lhs componentsSeparatedByCharactersInSet:sep];
    NSArray<NSString *> *b = [rhs componentsSeparatedByCharactersInSet:sep];
    NSUInteger n = MAX(a.count, b.count);
    for (NSUInteger i = 0; i < n; i++) {
        long long av = i < a.count ? a[i].longLongValue : 0;
        long long bv = i < b.count ? b[i].longLongValue : 0;
        if (av < bv) return -1;
        if (av > bv) return 1;
    }
    return 0;
}

@interface BtAppcastItem : NSObject
@property(nonatomic, copy) NSString *version;
@property(nonatomic, copy) NSString *shortVersion;
@property(nonatomic, copy) NSString *minimumSystemVersion;
@property(nonatomic, copy) NSString *channel;
@property(nonatomic, copy) NSString *releaseNotesURL;
@property(nonatomic, copy) NSString *url;
@property(nonatomic, copy) NSString *edSignature;
@end

@implementation BtAppcastItem
@end

@interface BtAppcastParser : NSObject <NSXMLParserDelegate>
@property(nonatomic, strong) NSMutableArray<BtAppcastItem *> *items;
@property(nonatomic, strong) BtAppcastItem *current;
@property(nonatomic, copy) NSString *captureElement;
@property(nonatomic, strong) NSMutableString *captureText;
@property(nonatomic) BOOL inItem;
@end

@implementation BtAppcastParser
- (instancetype)init {
    self = [super init];
    if (self) {
        _items = [NSMutableArray array];
    }
    return self;
}

- (void)parser:(NSXMLParser *)parser didStartElement:(NSString *)elementName namespaceURI:(NSString *)namespaceURI qualifiedName:(NSString *)qName attributes:(NSDictionary<NSString *, NSString *> *)attributeDict {
    (void)parser;
    (void)namespaceURI;
    (void)qName;
    NSString *name = bt_local_name(elementName);
    if ([name isEqualToString:@"item"]) {
        self.inItem = YES;
        self.current = [[BtAppcastItem alloc] init];
        self.captureElement = nil;
        self.captureText = nil;
        return;
    }
    if (!self.inItem || self.current == nil) return;
    if ([name isEqualToString:@"enclosure"]) {
        self.current.url = attributeDict[@"url"];
        NSString *sig = attributeDict[@"sparkle:edSignature"];
        if (sig.length == 0) sig = attributeDict[@"edSignature"];
        self.current.edSignature = sig;
        return;
    }
    self.captureElement = name;
    self.captureText = [NSMutableString string];
}

- (void)parser:(NSXMLParser *)parser foundCharacters:(NSString *)string {
    (void)parser;
    if (self.captureText != nil && string.length > 0) {
        [self.captureText appendString:string];
    }
}

- (void)parser:(NSXMLParser *)parser didEndElement:(NSString *)elementName namespaceURI:(NSString *)namespaceURI qualifiedName:(NSString *)qName {
    (void)parser;
    (void)namespaceURI;
    (void)qName;
    if (!self.inItem) return;
    NSString *name = bt_local_name(elementName);
    if ([name isEqualToString:@"item"]) {
        if (self.current != nil) {
            [self.items addObject:self.current];
        }
        self.current = nil;
        self.inItem = NO;
        self.captureElement = nil;
        self.captureText = nil;
        return;
    }
    if (self.current != nil && self.captureElement != nil && [name isEqualToString:self.captureElement]) {
        NSString *value = [self.captureText stringByTrimmingCharactersInSet:[NSCharacterSet whitespaceAndNewlineCharacterSet]];
        if ([name isEqualToString:@"version"]) {
            self.current.version = value;
        } else if ([name isEqualToString:@"shortVersionString"]) {
            self.current.shortVersion = value;
        } else if ([name isEqualToString:@"minimumSystemVersion"]) {
            self.current.minimumSystemVersion = value;
        } else if ([name isEqualToString:@"channel"]) {
            self.current.channel = value;
        } else if ([name isEqualToString:@"releaseNotesLink"] || [name isEqualToString:@"fullReleaseNotesLink"]) {
            if (self.current.releaseNotesURL.length == 0) self.current.releaseNotesURL = value;
        } else if ([name isEqualToString:@"edSignature"]) {
            self.current.edSignature = value;
        }
        self.captureElement = nil;
        self.captureText = nil;
    }
}
@end

static NSString *bt_os_version_string(void) {
    NSOperatingSystemVersion v = NSProcessInfo.processInfo.operatingSystemVersion;
    return [NSString stringWithFormat:@"%ld.%ld.%ld", (long)v.majorVersion, (long)v.minorVersion, (long)v.patchVersion];
}

static BtAppcastItem *bt_pick_update(NSArray<BtAppcastItem *> *items, NSString *currentVersion, NSString *currentBuild, NSString *channel, NSString *osVersion) {
    BtAppcastItem *best = nil;
    NSString *wantChannel = channel.length > 0 ? channel : @"stable";
    for (BtAppcastItem *item in items) {
        if (item.url.length == 0 || ![item.url hasPrefix:@"https://"]) continue;
        NSString *itemChannel = item.channel.length > 0 ? item.channel : @"stable";
        if ([itemChannel caseInsensitiveCompare:wantChannel] != NSOrderedSame) continue;
        if (item.minimumSystemVersion.length > 0 && bt_version_compare(osVersion, item.minimumSystemVersion) < 0) continue;
        NSString *itemVersion = item.shortVersion.length > 0 ? item.shortVersion : item.version;
        if (itemVersion.length == 0) continue;
        int cmp = bt_version_compare(itemVersion, currentVersion);
        if (cmp < 0) continue;
        if (cmp == 0) {
            if (item.version.length == 0 || currentBuild.length == 0 || bt_version_compare(item.version, currentBuild) <= 0) continue;
        }
        if (best == nil) {
            best = item;
            continue;
        }
        NSString *bestVersion = best.shortVersion.length > 0 ? best.shortVersion : best.version;
        int bestCmp = bt_version_compare(itemVersion, bestVersion);
        if (bestCmp > 0 || (bestCmp == 0 && bt_version_compare(item.version, best.version) > 0)) {
            best = item;
        }
    }
    return best;
}

static void bt_present_update_result(NSString *title, NSString *body, NSString *openURL) {
    if (![NSThread isMainThread]) {
        dispatch_async(dispatch_get_main_queue(), ^{
            bt_present_update_result(title, body, openURL);
        });
        return;
    }
    NSAlert *alert = [[NSAlert alloc] init];
    alert.messageText = title;
    alert.informativeText = body;
    if (openURL.length > 0) {
        [alert addButtonWithTitle:@"Open Release Page"];
        [alert addButtonWithTitle:@"Later"];
    } else {
        [alert addButtonWithTitle:@"OK"];
    }
    NSModalResponse response = [alert runModal];
    if (openURL.length > 0 && response == NSAlertFirstButtonReturn) {
        NSURL *url = [NSURL URLWithString:openURL];
        if (url != nil) {
            [[NSWorkspace sharedWorkspace] openURL:url];
        }
    }
}

static int32_t bt_mac_check_for_updates_impl(int quiet) {
    NSDictionary *info = [NSBundle mainBundle].infoDictionary ?: @{};
    NSString *currentVersion = info[@"CFBundleShortVersionString"] ?: @"0";
    id buildValue = info[@"CFBundleVersion"];
    NSString *currentBuild = buildValue != nil ? [NSString stringWithFormat:@"%@", buildValue] : @"0";
    NSString *channel = info[@"SUUpdateChannel"] ?: @"stable";
    NSString *envFeed = NSProcessInfo.processInfo.environment[@"BLOODTTY_UPDATE_FEED_URL"];
    NSString *feed = envFeed.length > 0 ? envFeed : info[@"SUFeedURL"];
    if (feed.length == 0) {
        feed = @"https://github.com/zaghloulme/bloodtty/releases/latest/download/appcast.xml";
    }
    if (![feed hasPrefix:@"https://"]) {
        if (!quiet) bt_present_update_result(@"Could not check for updates", @"The update feed URL must use HTTPS.", nil);
        return -1;
    }
    NSURL *url = [NSURL URLWithString:feed];
    if (url == nil) {
        if (!quiet) bt_present_update_result(@"Could not check for updates", @"The update feed URL is invalid.", nil);
        return -1;
    }
    NSURLSessionConfiguration *cfg = [NSURLSessionConfiguration ephemeralSessionConfiguration];
    cfg.timeoutIntervalForRequest = 15.0;
    cfg.timeoutIntervalForResource = 30.0;
    NSURLSession *session = [NSURLSession sessionWithConfiguration:cfg];
    NSURLSessionDataTask *task = [session dataTaskWithURL:url completionHandler:^(NSData *data, NSURLResponse *response, NSError *error) {
        if (error != nil || data == nil) {
            NSString *reason = error.localizedDescription ?: @"The update feed could not be downloaded.";
            if (!quiet) bt_present_update_result(@"Could not check for updates", reason, nil);
            [session finishTasksAndInvalidate];
            return;
        }
        if ([response isKindOfClass:[NSHTTPURLResponse class]]) {
            NSInteger status = ((NSHTTPURLResponse *)response).statusCode;
            if (status < 200 || status >= 300) {
                NSString *reason = [NSString stringWithFormat:@"The update feed returned HTTP %ld.", (long)status];
                if (!quiet) bt_present_update_result(@"Could not check for updates", reason, nil);
                [session finishTasksAndInvalidate];
                return;
            }
        }
        BtAppcastParser *parser = [[BtAppcastParser alloc] init];
        NSXMLParser *xml = [[NSXMLParser alloc] initWithData:data];
        xml.delegate = parser;
        BOOL parsed = [xml parse];
        if (!parsed || parser.items.count == 0) {
            if (!quiet) bt_present_update_result(@"Could not check for updates", @"The update feed could not be parsed.", nil);
            [session finishTasksAndInvalidate];
            return;
        }
        BtAppcastItem *item = bt_pick_update(parser.items, currentVersion, currentBuild, channel, bt_os_version_string());
        if (item == nil) {
            if (!quiet) {
                NSString *body = [NSString stringWithFormat:@"Bloodtty %@ (build %@) is the latest version.", currentVersion, currentBuild];
                bt_present_update_result(@"You're up to date", body, nil);
            }
        } else {
            NSString *newVersion = item.shortVersion.length > 0 ? item.shortVersion : item.version;
            NSString *newBuild = item.version.length > 0 ? item.version : @"?";
            NSString *body = [NSString stringWithFormat:@"You are running %@ (build %@). Version %@ (build %@) is available. Open the release page to download the update.", currentVersion, currentBuild, newVersion, newBuild];
            NSString *openURL = item.releaseNotesURL.length > 0 ? item.releaseNotesURL : item.url;
            NSString *title = [NSString stringWithFormat:@"Bloodtty %@ is available", newVersion];
            bt_present_update_result(title, body, openURL);
        }
        [session finishTasksAndInvalidate];
    }];
    [task resume];
    return 0;
}

int32_t bt_mac_check_for_updates(void) {
    if (bt_sparkle_available()) {
        if (![NSThread isMainThread]) {
            dispatch_async(dispatch_get_main_queue(), ^{
                SPUStandardUpdaterController *ctrl = bt_sparkle_controller();
                if (ctrl) [ctrl checkForUpdates:nil];
            });
            return 0;
        }
        SPUStandardUpdaterController *ctrl = bt_sparkle_controller();
        if (ctrl) {
            [ctrl checkForUpdates:nil];
            return 0;
        }
    }
    return bt_mac_check_for_updates_impl(0);
}

int32_t bt_mac_check_for_updates_quiet(void) {
    if (bt_sparkle_available()) {
        if (![NSThread isMainThread]) {
            dispatch_async(dispatch_get_main_queue(), ^{
                SPUStandardUpdaterController *ctrl = bt_sparkle_controller();
                if (ctrl) [ctrl.updater checkForUpdatesInBackground];
            });
            return 0;
        }
        SPUStandardUpdaterController *ctrl = bt_sparkle_controller();
        if (ctrl != nil) {
            [ctrl.updater checkForUpdatesInBackground];
            return 0;
        }
    }
    return bt_mac_check_for_updates_impl(1);
}
