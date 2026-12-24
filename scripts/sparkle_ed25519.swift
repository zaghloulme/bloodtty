import CryptoKit
import Foundation

func fail(_ message: String) -> Never {
    FileHandle.standardError.write(Data((message + "\n").utf8))
    exit(1)
}

func readKey(_ raw: String) throws -> Data {
    let trimmed = raw.trimmingCharacters(in: .whitespacesAndNewlines)
    let text: String
    if FileManager.default.fileExists(atPath: trimmed) {
        text = try String(contentsOfFile: trimmed, encoding: .utf8).trimmingCharacters(in: .whitespacesAndNewlines)
    } else {
        text = trimmed
    }
    guard let data = Data(base64Encoded: text) else {
        throw NSError(domain: "sparkle_ed25519", code: 1, userInfo: [NSLocalizedDescriptionKey: "invalid base64 key"])
    }
    guard data.count == 32 else {
        throw NSError(domain: "sparkle_ed25519", code: 2, userInfo: [NSLocalizedDescriptionKey: "Ed25519 key must be 32 raw bytes"])
    }
    return data
}

func writeFile(_ path: String, _ text: String, mode: Int) throws {
    let url = URL(fileURLWithPath: path)
    try FileManager.default.createDirectory(at: url.deletingLastPathComponent(), withIntermediateDirectories: true)
    try text.write(to: url, atomically: true, encoding: .utf8)
    try FileManager.default.setAttributes([.posixPermissions: NSNumber(value: mode)], ofItemAtPath: path)
}

func usage() -> Never {
    fail("usage: sparkle_ed25519.swift keygen <private-out> <public-out> | public <private-key> | sign <private-key> <artifact> [signature-out] | verify <public-key> <artifact> <signature-base64>")
}

do {
    let args = Array(CommandLine.arguments.dropFirst())
    guard let command = args.first else { usage() }
    switch command {
    case "keygen":
        guard args.count == 3 else { usage() }
        let privateKey = Curve25519.Signing.PrivateKey()
        let privateOut = args[1]
        let publicOut = args[2]
        try writeFile(privateOut, privateKey.rawRepresentation.base64EncodedString() + "\n", mode: 0o600)
        try writeFile(publicOut, privateKey.publicKey.rawRepresentation.base64EncodedString() + "\n", mode: 0o644)
    case "public":
        guard args.count == 2 else { usage() }
        let privateData = try readKey(args[1])
        let privateKey = try Curve25519.Signing.PrivateKey(rawRepresentation: privateData)
        print(privateKey.publicKey.rawRepresentation.base64EncodedString())
    case "sign":
        guard args.count == 3 || args.count == 4 else { usage() }
        let privateData = try readKey(args[1])
        let privateKey = try Curve25519.Signing.PrivateKey(rawRepresentation: privateData)
        let data = try Data(contentsOf: URL(fileURLWithPath: args[2]), options: .mappedIfSafe)
        let signature = try privateKey.signature(for: data)
        let encoded = signature.base64EncodedString()
        if args.count == 4 {
            try writeFile(args[3], encoded + "\n", mode: 0o644)
        } else {
            print(encoded)
        }
    case "verify":
        guard args.count == 4 else { usage() }
        let publicData = try readKey(args[1])
        let publicKey = try Curve25519.Signing.PublicKey(rawRepresentation: publicData)
        let data = try Data(contentsOf: URL(fileURLWithPath: args[2]), options: .mappedIfSafe)
        guard let signature = Data(base64Encoded: args[3].trimmingCharacters(in: .whitespacesAndNewlines)) else {
            fail("invalid base64 signature")
        }
        if !publicKey.isValidSignature(signature, for: data) {
            fail("signature verification failed")
        }
    case "version":
        print("sparkle-ed25519 1")
    default:
        usage()
    }
} catch {
    fail("sparkle_ed25519: \(error.localizedDescription)")
}
