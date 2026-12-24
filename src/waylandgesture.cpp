/*
 * SPDX-FileCopyrightText: 2026 LingmoOS Team
 * SPDX-License-Identifier: GPL-3.0-or-later
 */
#include "waylandgesture.h"

#include <QDBusArgument>
#include <QDBusConnection>
#include <QDBusMessage>
#include <QDBusReply>
#include <QGuiApplication>
#include <QLoggingCategory>
#include <QScreen>

Q_LOGGING_CATEGORY(lcWaylandGesture, "lingmo.fileaction.gesture", QtInfoMsg)

static const QString Service = QStringLiteral("org.kde.KWin");
static const QString Path = QStringLiteral("/com/lingmo/DragGesture");
static const QString Interface = QStringLiteral("com.lingmo.DragGesture");

static QDBusMessage call(const QString &method)
{
    return QDBusMessage::createMethodCall(Service, Path, Interface, method);
}

WaylandDragGesture::WaylandDragGesture(QObject *parent)
    : DragGesture(parent)
{
    m_valid = !context().isEmpty();
    if (!m_valid) {
        qWarning() << "lingmo-fileaction: KWin's lingmo_draggesture plugin isn't loaded, the drag gesture is off";
        return;
    }
    QDBusConnection bus = QDBusConnection::sessionBus();
    bus.connect(Service, Path, Interface, QStringLiteral("DragStarted"), this, SLOT(onDragStarted()));
    bus.connect(Service, Path, Interface, QStringLiteral("DragEnded"), this, SLOT(onDragEnded(bool)));
    bus.connect(Service, Path, Interface, QStringLiteral("Tapped"), this, SLOT(onTapped(QString,int,int,int)));
    bus.connect(Service, Path, Interface, QStringLiteral("Key"), this, SLOT(onKey(QString)));
}

QVariantMap WaylandDragGesture::context() const
{
    const QDBusReply<QVariantMap> reply = QDBusConnection::sessionBus().call(call(QStringLiteral("Context")), QDBus::Block, 1000);
    return reply.isValid() ? reply.value() : QVariantMap();
}

void WaylandDragGesture::onDragStarted()
{
    qCDebug(lcWaylandGesture) << "drag started";
    m_dragActive = true;
    Q_EMIT dragStarted();
}

void WaylandDragGesture::onDragEnded(bool dropped)
{
    qCDebug(lcWaylandGesture) << "drag ended; dropped" << dropped;
    m_dragActive = false;
    Q_EMIT dragEnded();
}

void WaylandDragGesture::onTapped(const QString &key, int held, int x, int y)
{
    qCDebug(lcWaylandGesture) << "tap" << key << held << "ms at" << x << y;
    if (held <= m_tapMs)
        Q_EMIT tapped(key);
}

void WaylandDragGesture::onKey(const QString &key)
{
    Q_EMIT keyDuringDrag(key);
}

void WaylandDragGesture::nudgePointer()
{
    if (m_dragActive)
        QDBusConnection::sessionBus().send(call(QStringLiteral("Nudge")));
}

QString WaylandDragGesture::activeWindowClass() const
{
    return context().value(QStringLiteral("activeWindow")).toString().toLower();
}

QPoint WaylandDragGesture::pointerPosition() const
{
    const QVariantMap now = context();
    if (now.contains(QStringLiteral("x")))
        return QPoint(now.value(QStringLiteral("x")).toInt(), now.value(QStringLiteral("y")).toInt());
    const QScreen *screen = QGuiApplication::primaryScreen();
    return screen ? screen->geometry().center() : QPoint();
}
