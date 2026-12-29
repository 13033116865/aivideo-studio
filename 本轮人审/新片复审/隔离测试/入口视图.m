#import <Cocoa/Cocoa.h>
#import <WebKit/WebKit.h>

// 人审页使用一次性 WebKit 视图，只允许导航到启动时指定的 file URL。
static WKWebView *view;
static NSWindow *window;
static NSURL *page;
static NSDictionary *plan;
static NSString *test;
static void finish(NSDictionary *value, int code) {
    NSData *data=[NSJSONSerialization dataWithJSONObject:value options:0 error:nil];
    fwrite(data.bytes,1,data.length,stdout);
    fflush(stdout);
    [window orderOut:nil];
    exit(code);
}
static void fail(NSString *message) { finish(@{@"失败":message?:@"未知错误"},2); }
@interface Tester : NSObject <WKNavigationDelegate>
@end
@implementation Tester
- (void)webView:(WKWebView *)w decidePolicyForNavigationAction:(WKNavigationAction *)action decisionHandler:(void (^)(WKNavigationActionPolicy))done {
    NSString *review=[[page.path stringByDeletingLastPathComponent] stringByAppendingPathComponent:@"新片复审.html"];
    BOOL ok=action.request.URL.isFileURL && ([action.request.URL.path isEqualToString:page.path] || [action.request.URL.path isEqualToString:review]);
    done(ok?WKNavigationActionPolicyAllow:WKNavigationActionPolicyCancel);
    if (!ok) fail(@"拒绝非本页导航");
}
- (void)webView:(WKWebView *)w didFailProvisionalNavigation:(WKNavigation *)nav withError:(NSError *)e {fail(e.description);}
- (void)webView:(WKWebView *)w didFailNavigation:(WKNavigation *)nav withError:(NSError *)e {fail(e.description);}
- (void)webViewWebContentProcessDidTerminate:(WKWebView *)w {fail(@"内容进程已结束");}
- (void)webView:(WKWebView *)w didFinishNavigation:(WKNavigation *)nav {
    if([w.URL.path isEqualToString:page.path]){
        NSString *command=[NSString stringWithFormat:@"document.querySelectorAll('main a.film')[%d].click()",[plan[@"index"] intValue]];
        [w evaluateJavaScript:command completionHandler:^(id response,NSError *e){if(e)fail(e.description);}];return;
    }
    [w callAsyncJavaScript:test arguments:@{@"plan":plan} inFrame:nil inContentWorld:WKContentWorld.pageWorld completionHandler:^(id result,NSError *err){
        if(err)fail(err.description);
        if(![result isKindOfClass:NSDictionary.class]) fail(@"无浏览器回执");
        finish(result,[result[@"通过"] boolValue]?0:2);
    }];
}
@end
static Tester *delegate;
int main(int argc,const char**argv) {
    @autoreleasepool {
        if(argc!=4)return 2;
        NSString *root=@"/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室";
        page=[NSURL fileURLWithPath:@(argv[1])];
        if(![page.path hasPrefix:[root stringByAppendingString:@"/本轮人审/新片复审/"]])return 2;
        plan=[NSJSONSerialization JSONObjectWithData:[NSData dataWithContentsOfFile:@(argv[2])] options:0 error:nil];
        test=[NSString stringWithContentsOfFile:@(argv[3]) encoding:NSUTF8StringEncoding error:nil];
        if(!plan || !test)return 2;
        [NSApplication sharedApplication];
        [NSApp setActivationPolicy:NSApplicationActivationPolicyAccessory];
        WKWebViewConfiguration *config=[WKWebViewConfiguration new];
        config.websiteDataStore=WKWebsiteDataStore.nonPersistentDataStore;
        config.allowsAirPlayForMediaPlayback=NO;
        config.preferences.javaScriptCanOpenWindowsAutomatically=NO;
        if(@available(macOS 14,*)) config.preferences.inactiveSchedulingPolicy=WKInactiveSchedulingPolicyNone;
        NSRect rect=NSMakeRect(0,0,1280,850);
        window=[[NSWindow alloc] initWithContentRect:rect styleMask:NSWindowStyleMaskBorderless backing:NSBackingStoreBuffered defer:NO];
        window.ignoresMouseEvents=YES;
        window.alphaValue=0.02;
        window.level=NSFloatingWindowLevel;
        window.hidesOnDeactivate=NO;
        view=[[WKWebView alloc] initWithFrame:rect configuration:config];
        delegate=[Tester new]; view.navigationDelegate=delegate;
        window.contentView=view;
        [window orderFrontRegardless];
        [view loadFileURL:page allowingReadAccessToURL:[NSURL fileURLWithPath:root isDirectory:YES]];
        dispatch_after(dispatch_time(DISPATCH_TIME_NOW,10*NSEC_PER_SEC),dispatch_get_main_queue(),^{fail(@"入口跳转超时");});
        [NSApp run];
    }
    return 2;
}
