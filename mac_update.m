#import <AppKit/AppKit.h>
#import <Foundation/Foundation.h>
#import <Security/Security.h>

extern const CFStringRef kSecAttrKeyTypeEd25519;
extern const CFStringRef kSecKeyAlgorithmEdDSASignatureMessageCurve25519SHA512;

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

static NSData *bt_b64decode(NSString *value) {
    if (value.length == 0) return nil;
    return [[NSData alloc] initWithBase64EncodedString:value options:NSDataBase64DecodingIgnoreUnknownCharacters];
}

static BOOL bt_verify_ed25519(NSData *pub, NSData *msg, NSData *sig) {
    if (pub.length != 32 || sig.length != 64 || msg.length == 0) return NO;
    NSDictionary *attrs = @{
        (__bridge id)kSecAttrKeyType: (__bridge id)kSecAttrKeyTypeEd25519,
        (__bridge id)kSecAttrKeyClass: (__bridge id)kSecAttrKeyClassPublic,
    };
    CFErrorRef err = NULL;
    SecKeyRef key = SecKeyCreateWithData((__bridge CFDataRef)pub, (__bridge CFDictionaryRef)attrs, &err);
    if (err != NULL) CFRelease(err);
    if (key == NULL) return NO;
    CFErrorRef verr = NULL;
    BOOL ok = SecKeyVerifySignature(key, kSecKeyAlgorithmEdDSASignatureMessageCurve25519SHA512,
                                    (__bridge CFDataRef)msg, (__bridge CFDataRef)sig, &verr);
    if (verr != NULL) CFRelease(verr);
    CFRelease(key);
    return ok;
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
        if (!quiet) bt_present_update_result(@"Could not check for updates", @"The update address must use HTTPS.", nil);
        return -1;
    }
    NSURL *url = [NSURL URLWithString:feed];
    if (url == nil) {
        if (!quiet) bt_present_update_result(@"Could not check for updates", @"The update address is not valid.", nil);
        return -1;
    }
    NSData *publicKey = bt_b64decode(info[@"SUPublicEDKey"]);
    NSURLSessionConfiguration *cfg = [NSURLSessionConfiguration ephemeralSessionConfiguration];
    cfg.timeoutIntervalForRequest = 15.0;
    cfg.timeoutIntervalForResource = 30.0;
    NSURLSession *session = [NSURLSession sessionWithConfiguration:cfg];
    NSURLSessionDataTask *task = [session dataTaskWithURL:url completionHandler:^(NSData *data, NSURLResponse *response, NSError *error) {
        if (error != nil || data == nil) {
            NSString *reason = error.localizedDescription ?: @"The update information could not be downloaded.";
            if (!quiet) bt_present_update_result(@"Could not check for updates", reason, nil);
            [session finishTasksAndInvalidate];
            return;
        }
        if ([response isKindOfClass:[NSHTTPURLResponse class]]) {
            NSInteger status = ((NSHTTPURLResponse *)response).statusCode;
            if (status < 200 || status >= 300) {
                NSString *reason = [NSString stringWithFormat:@"The update server returned HTTP %ld.", (long)status];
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
            if (!quiet) bt_present_update_result(@"Could not check for updates", @"The update information could not be read.", nil);
            [session finishTasksAndInvalidate];
            return;
        }
        BtAppcastItem *item = bt_pick_update(parser.items, currentVersion, currentBuild, channel, bt_os_version_string());
        if (item == nil) {
            if (!quiet) {
                NSString *body = [NSString stringWithFormat:@"Bloodtty %@ (build %@) is the latest version.", currentVersion, currentBuild];
                bt_present_update_result(@"You're up to date", body, nil);
            }
            [session finishTasksAndInvalidate];
            return;
        }
        NSString *newVersion = item.shortVersion.length > 0 ? item.shortVersion : item.version;
        NSString *newBuild = item.version.length > 0 ? item.version : @"?";
        NSString *openURL = item.releaseNotesURL.length > 0 ? item.releaseNotesURL : item.url;
        NSURL *artifactURL = [NSURL URLWithString:item.url];
        NSData *signature = bt_b64decode(item.edSignature);
        if (publicKey.length != 32 || signature.length != 64 || artifactURL == nil || ![item.url hasPrefix:@"https://"]) {
            if (!quiet) bt_present_update_result(@"Could not verify update", @"The update is missing a valid signed artifact.", nil);
            [session finishTasksAndInvalidate];
            return;
        }
        NSURLSession *artifactSession = [NSURLSession sessionWithConfiguration:cfg];
        NSURLSessionDataTask *artifactTask = [artifactSession dataTaskWithURL:artifactURL completionHandler:^(NSData *artifact, NSURLResponse *artifactResponse, NSError *artifactError) {
            BOOL verified = NO;
            if (artifactError == nil && artifact != nil && [artifactResponse isKindOfClass:[NSHTTPURLResponse class]]) {
                NSInteger code = ((NSHTTPURLResponse *)artifactResponse).statusCode;
                verified = code >= 200 && code < 300 && bt_verify_ed25519(publicKey, artifact, signature);
            }
            [artifactSession finishTasksAndInvalidate];
            [session finishTasksAndInvalidate];
            if (!verified) {
                if (!quiet) bt_present_update_result(@"Could not verify update", @"The downloaded update failed signature verification.", nil);
                return;
            }
            NSString *body = [NSString stringWithFormat:@"You're running %@ (build %@). Open the release page to download version %@ (build %@).", currentVersion, currentBuild, newVersion, newBuild];
            NSString *title = [NSString stringWithFormat:@"Bloodtty %@ is available", newVersion];
            bt_present_update_result(title, body, openURL);
        }];
        [artifactTask resume];
    }];
    [task resume];
    return 0;
}

int32_t bt_mac_check_for_updates(void) {
    return bt_mac_check_for_updates_impl(0);
}

int32_t bt_mac_check_for_updates_quiet(void) {
    return bt_mac_check_for_updates_impl(1);
}
