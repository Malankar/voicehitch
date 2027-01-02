// VoiceHitch's add-on for fcitx5: shows the words of a running dictation in the
// text box that has focus. They are "preedit" text, the kind an input method shows
// while a word is being composed, so they are not in the document yet and vanish
// without a trace. VoiceHitch pastes the final text itself.

#include <fcitx-utils/dbus/bus.h>
#include <fcitx-utils/dbus/objectvtable.h>
#include <fcitx-utils/utf8.h>
#include <fcitx/addonfactory.h>
#include <fcitx/addonmanager.h>
#include <fcitx/inputcontext.h>
#include <fcitx/inputcontextmanager.h>
#include <fcitx/inputpanel.h>
#include <fcitx/instance.h>
#include <fcitx-module/dbus/dbus_public.h>

namespace {

// A Wayland message holds 4096 bytes; a longer one ends the connection.
constexpr size_t maxBytes = 2000;

class LiveText : public fcitx::AddonInstance, public fcitx::dbus::ObjectVTable<LiveText> {
public:
    explicit LiveText(fcitx::Instance *instance)
        : instance_(instance), bus_(instance->addonManager().addon("dbus", true)->call<fcitx::IDBusModule::bus>()) {
        bus_->addObjectVTable("/voicehitch", "io.github.malankar.VoiceHitch.LiveText", *this);
        bus_->flush();
    }

    // Shows the text, or takes it away when it is empty. False when no text box can show it.
    bool show(const std::string &text) {
        auto *context = instance_->inputContextManager().lastFocusedInputContext();
        if (auto *old = shown_.get(); old && (old != context || text.empty())) {
            set(old, "");
            shown_.unwatch();
        }
        if (text.empty()) {
            return true;
        }
        if (!context || !context->hasFocus() || text.size() > maxBytes || !fcitx::utf8::validate(text)) {
            return false;
        }
        const auto flags = context->capabilityFlags();
        if (!flags.test(fcitx::CapabilityFlag::Preedit) || flags.test(fcitx::CapabilityFlag::Password)) {
            return false;
        }
        set(context, text);
        shown_ = context->watch();
        return true;
    }

private:
    static void set(fcitx::InputContext *context, const std::string &text) {
        fcitx::Text preedit;
        if (!text.empty()) {
            preedit.append(text, fcitx::TextFormatFlag::Underline);
            preedit.setCursor(static_cast<int>(text.size()));
        }
        context->inputPanel().setClientPreedit(preedit);
        context->updatePreedit();
    }

    FCITX_OBJECT_VTABLE_METHOD(show, "Show", "s", "b");

    fcitx::Instance *instance_;
    fcitx::dbus::Bus *bus_;
    fcitx::TrackableObjectReference<fcitx::InputContext> shown_;
};

class LiveTextFactory : public fcitx::AddonFactory {
    fcitx::AddonInstance *create(fcitx::AddonManager *manager) override { return new LiveText(manager->instance()); }
};

} // namespace

FCITX_ADDON_FACTORY_V2(voicehitch, LiveTextFactory)
