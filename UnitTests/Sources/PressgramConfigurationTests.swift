//
// Copyright 2026 Pressgram contributors.
//
// SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-Element-Commercial.
// Please see LICENSE files in the repository root for full details.
//

@testable import ElementX
import Foundation
import Testing

struct PressgramConfigurationTests {
    @Test
    func debugAccountProvider() {
        let settings = AppSettings.volatile()
        #expect(settings.accountProviders == [.managed(serverName: "x.pgram.im", baseURL: "https://matrix.x.pgram.im")])
        #expect(!settings.allowOtherAccountProviders)
        settings.previousServers = ["pgram.im"]
        #expect(settings.defaultAccountProvider.serverNameOrBaseURL == "x.pgram.im")
    }

    @Test
    func debugAuthentication() {
        let settings = AppSettings.volatile()
        let metadata = settings.oAuthConfiguration
        #expect(metadata.clientName == "Pressgram Dev")
        #expect(metadata.redirectURI.absoluteString == "im.pgram.ios.debug:/oauth/callback")
        for url in [metadata.clientURI, metadata.logoURI, metadata.tosURI, metadata.policyURI] {
            #expect(url.scheme == "https")
            #expect(url.host() == "pgram.im")
        }
    }

    @Test
    func debugServices() {
        let settings = AppSettings.volatile()
        #expect(settings.pusherAppID == "im.pgram.ios.debug")
        #expect(settings.pushGatewayNotifyEndpoint.absoluteString == "https://push.pgram.im/_matrix/push/v1/notify")
        #expect(!settings.canPromptForAnalytics)
        #expect(!settings.bundledBugReportRageshakeConfiguration.isEnabled)
        #expect(settings.backgroundAppRefreshTaskIdentifier == "im.pgram.ios.debug.background.refresh")
        #expect(settings.searchBackfillTaskIdentifier == "im.pgram.ios.debug.background.search-backfill")
    }
}
