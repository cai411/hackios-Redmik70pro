"""Reconcile z108's packed-strip queue and the complete driver receipt chain."""
from manet_z23_layers import record


def audit(lines, prior):
    reasons = record(lines, 'manet-z108: ',
                     'cooldown touch live whole panel other collect closed failed budget phase plan waiting direct')
    queue = record(lines, 'manet-z108q: ',
                   'saved drained expired canceled pending retries busy unready')
    times = record(lines, 'manet-z108t: ', 'repeat save submit check use delay cost')
    sel = prior['admission106']
    bands = prior['bands106']
    if sum(reasons.values()) != sel['repeated']:
        raise ValueError('z108 repeated candidate outcomes')
    can_save = sum(reasons[k] for k in ('cooldown', 'live', 'whole', 'panel', 'other', 'collect'))
    if (queue['saved'] > min(1, can_save)
            or sum(queue[k] for k in ('drained', 'expired', 'canceled', 'pending')) != queue['saved']
            or reasons['direct'] + queue['drained'] != sel['selected']
            or sel['selected'] > 1 or (sel['selected'] and queue['pending'])
            or (not queue['saved'] and (reasons['waiting'] or queue['retries']))
            or queue['busy'] + queue['unready'] + queue['drained'] + queue['expired'] > queue['retries']):
        raise ValueError('z108 deferred queue accounting')

    counts = dict(repeat=sel['repeated'], save=queue['saved'], submit=sel['selected'],
                  check=sum(b['checked'] for b in bands), use=sum(b['used'] for b in bands))
    if any(bool(times[k]) != bool(n) for k, n in counts.items()):
        raise ValueError('z108 missing or unexpected first occurrence')
    observed = [times[k] for k in counts if times[k]]
    if (observed != sorted(observed)
            or (times['use'] and not times['check'])
            or (times['check'] and not times['submit'])
            or (times['cost'] and not times['save'])
            or times['delay'] != (times['submit'] - times['save'] if queue['drained'] else 0)
            or (queue['drained'] and not times['cost'] <= times['delay'] < 33334)):
        raise ValueError('z108 timestamp order or deferred interval')
    return dict(reasons108=reasons, queue108=queue, times108=times)


def receipts(data, timing, verified):
    """Reject missing writes even outside the held windows. An unchanged swap
    has zero pixels and no fence. Only a diagnosed first unchecked swap may
    lack a receipt for an update, and it never earns a verified verdict.
    """
    rows = timing['rows']
    if not rows or len(rows) != data['retained']['samples']:
        raise ValueError('incomplete driver trace')
    if verified is True:
        if (data['errors'] or data['touch']['timing_verified'] is not True
                or data['retained']['unconfirmed'] or data.get('confirmed_only')
                or data.get('target_accounting', {}).get('verified') is not True
                or timing.get('unchecked') is not None):
            raise ValueError('unverified receipt marked as verified')
    elif not (verified is False and timing.get('verified') is False
              and data['touch']['timing_verified'] is False
              and data['errors'] == ['missing verified gesture timing']
              and data['timing'].get('reason') == 'unchecked swaps'
              and data['retained']['unconfirmed'] == 1
              and rows[0]['phase'] == 2 and rows[0]['frame'] == timing['unchecked']
              and not rows[0]['fence']):
        raise ValueError('unsupported diagnostic window')

    expected = 0x3802  # the warmup consumed sequence number 1
    for i, row in enumerate(rows):
        if i and (row['frame'] != rows[i-1]['frame']+1 or row['end'] < rows[i-1]['end']):
            raise ValueError('out-of-order driver trace')
        if not row['fence']:
            if row['pixels'] and (i or verified):
                raise ValueError('missing driver receipt')
            continue
        if row['fence'] != expected or not row['pixels']:
            raise ValueError('inconsistent driver fence')
        expected += 1
    count = expected - 0x3802
    if not count or (not verified and count != timing['writes']):
        raise ValueError('driver receipt count')
    return count
