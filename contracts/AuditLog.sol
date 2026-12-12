// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

contract AuditLog {
    struct LogEntry {
        bytes32 logHash;
        uint256 timestamp;
        address recorder;
        bool exists;
    }

    address public owner;
    mapping(uint256 => LogEntry) private entries;
    uint256 public totalEntries;

    event LogRecorded(uint256 indexed eventId, bytes32 logHash, uint256 timestamp);

    modifier onlyOwner() {
        require(msg.sender == owner, "Only owner can record logs");
        _;
    }

    constructor() {
        owner = msg.sender;
    }

    function recordLog(uint256 eventId, bytes32 logHash) external onlyOwner {
        require(!entries[eventId].exists, "Log already recorded");
        entries[eventId] = LogEntry(logHash, block.timestamp, msg.sender, true);
        totalEntries++;
        emit LogRecorded(eventId, logHash, block.timestamp);
    }

    function getLog(uint256 eventId)
        external
        view
        returns (bytes32 logHash, uint256 timestamp, address recorder)
    {
        require(entries[eventId].exists, "Log not found");
        LogEntry memory e = entries[eventId];
        return (e.logHash, e.timestamp, e.recorder);
    }

    function verifyLog(uint256 eventId, bytes32 logHash) external view returns (bool) {
        if (!entries[eventId].exists) return false;
        return entries[eventId].logHash == logHash;
    }
}
