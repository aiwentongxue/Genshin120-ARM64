#pragma once

namespace limiter {
constexpr int target = 120;
enum class Action { wait, hold, set, reject };

// -1 is the client's initialization sentinel. Never override it.
constexpr Action decide(int current) noexcept {
    switch (current) {
        case -1: return Action::wait;
        case target: return Action::hold;
        case 30:
        case 45:
        case 60: return Action::set;
        default: return Action::reject;
    }
}
}
