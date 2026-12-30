"""Cross-check the three z107 counters with the existing full-row counters."""
from manet_z23_layers import record


def audit(lines, prior):
    # These are distinct populations. Never extrapolate the 1/64 worker sample
    # to all submitted work or subtract it from the exact nonzero copy count.
    sampled = record(lines, 'manet-z107: ',
                     'total flagged step x y center view bounds accepted')
    pack = record(lines, 'manet-z107p: ',
                  'tested flagged step x small phase bounds eligible selected_flag project')
    copied = record(lines, 'manet-z107c: ', 'flagged checks copied')
    sel = prior['admission106']
    cpu = prior['copies106']
    if (sampled['total'] != sum(sampled[k] for k in ('step','x','y','center'))
            or sampled['flagged'] > sampled['total']
            or sum(sampled[k] for k in ('view','bounds','accepted')) > sampled['center']):
        raise ValueError('z107 worker sample counts')
    if (pack['tested'] != sum(pack[k] for k in ('step','x','small','phase','bounds','eligible'))
            or pack['flagged'] > pack['tested']
            or pack['eligible'] != sel['eligible']
            or pack['selected_flag'] > min(1, sel['selected'], pack['flagged'])
            or sel['selected'] - pack['selected_flag'] > pack['tested'] - pack['flagged']):
        raise ValueError('z107 packed admission')
    if (copied['flagged'] != copied['checks'] + copied['copied']
            or copied['checks'] > cpu['checks']
            or copied['copied'] > cpu['copy1'] + cpu['copy2']):
        raise ValueError('z107 nonzero parameter copy counts')
    return dict(sample107=sampled, packed107=pack, copy107=copied)
