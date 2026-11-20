// Loaded by Frappe's native per-site Socket.IO app handler mechanism.
module.exports = function distribution_handlers(socket) {
	let pending, expiry;
	const prefix = 'distribution:doctype:';
	const leave = () => {
		clearTimeout(expiry);
		for (const room of socket.rooms) if (room.startsWith(prefix)) socket.leave(room);
	};
	async function subscribe() {
		try {
			const response = await socket.frappe_request(
				'/api/method/distribution_suite.realtime.subscription_doctypes', {},
				{signal: AbortSignal.timeout(8000)}
			);
			if (!response.ok) throw Error('Permission request failed');
			const {message: doctypes} = await response.json();
			if (!Array.isArray(doctypes) || doctypes.length > 64 ||
				doctypes.some(name => typeof name !== 'string' || !name.length || name.length > 140)) {
				throw Error('Invalid permission response');
			}
			leave();
			if (!socket.connected) return {ok:false};
			await Promise.all(doctypes.map(name => socket.join(prefix + name)));
			// Activity hints expire too; renewal always checks the current native permissions.
			expiry = setTimeout(() => {
				leave(); socket.emit('distribution_subscription_expired');
			}, 60000);
			expiry.unref?.();
			return {ok:true, doctypes};
		} catch (_) {
			leave();
			return {ok:false};
		}
	}
	socket.on('distribution_subscribe', async acknowledge => {
		if (typeof acknowledge !== 'function') return;
		if (socket.user === 'Guest' || socket.user_type !== 'System User') {
			leave(); acknowledge({ok:false}); return;
		}
		if (!pending) pending = subscribe().finally(() => { pending = null; });
		acknowledge(await pending);
	});
	socket.on('disconnect', () => clearTimeout(expiry));
};
