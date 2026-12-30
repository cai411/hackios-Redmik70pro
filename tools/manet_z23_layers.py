"""Reconcile z23 GPU layer pairs, client adoption and independent display swaps."""
from hashlib import sha256
from pathlib import Path
import json
import re
import sys

from manet_var53c37z20e_log import live_transcript, primary, measure

DIST = Path(__file__).resolve().parents[1] / 'dist'
LIMIT = 96
AREA = 828 * 1792
KERNEL = 'submitted done timeout pixels'
CLIENT = 'sent ok failed seq pixels audit bad worst'
GROUP = 'sources pairs queued first reuse direct full'
IMAGES = 'image_calls image_jobs image_used packed_rows'
SPAN, ROWS = 256, 128


def record(lines, prefix, keys):
    fields = keys.split()
    matching = [line for line in lines if line.startswith(prefix)]
    if len(matching) != 1:
        raise ValueError(f'{prefix.strip()} count {len(matching)}')
    pattern = ' '.join(k + r'=([0-9]{1,10})' for k in fields)
    found = re.fullmatch(pattern, matching[0][len(prefix):])
    if not found or any(int(s) > 0xffffffff for s in found.groups()):
        raise ValueError('invalid ' + prefix.strip())
    return dict(zip(fields, map(int, found.groups()), strict=True))


def display_swaps(main):
    # Count only verified writes during the original eight gesture phases.
    # Missing traces are unknown, never zero. A full CA write does not prove
    # that the panel driver received more than one surface.
    if 'manet-c30: D32 records=' not in main:
        return None
    trace = []
    d = measure(main, trace=trace)
    if not d['all_logged'] or d['invalid'] or d['bad'] or d['failures'] or d['retained']['unconfirmed']:
        return None
    gpu = [row for row, _ in trace if row['m'] == 1]
    if not gpu or [r['n'] for r in gpu] != list(range(2, len(gpu)+2)):
        return None
    return sum(r['l'] > 1 for r in gpu)


def clip_jobs(main, client):
    """Identify two-row jobs independently. Never credit them as images."""
    lines=main.splitlines()
    if 'manet-z29clip:' not in main or 'manet-z55: job=' not in main:
        return None
    clip=record(lines,'manet-z29clip: ','seen adjacent sent audited hits pixels')
    if not clip['sent']:
        if clip['audited'] or clip['hits'] or clip['pixels']:
            raise ValueError('unsubmitted clip result')
        return None
    if not (clip['sent']==clip['audited']<=12 and clip['sent']<=clip['adjacent']<=clip['seen']
            and 16*clip['hits']<=clip['pixels']<=828*clip['hits'] and client['sent']==client['ok']
            and client['ok']==client['audit'] and not client['bad']):
        raise ValueError('clip audit')
    from manet_z55_timing import correlate
    trace=correlate(main,client,{})
    jobs=trace['jobs']
    if trace['errors'] or sum(j['w']*j['h'] for j in jobs)!=client['pixels']:
        raise ValueError('clip trace')
    candidates=[j for j in jobs if j['h']==2 and j['queue']]
    if len(candidates)!=clip['sent'] or not all(16<=j['w']<=828 for j in candidates):
        raise ValueError('ambiguous clip records')
    return dict(count=len(candidates),area=sum(j['w']*2 for j in candidates),
                groups=[sum(j['g']==g for j in candidates) for g in (1,2,3)],
                jobs=[j['job'] for j in candidates],replayed=clip['pixels'])


def analyze(main, *, require_texture=False):
    lines = main.splitlines()
    errors = []
    result = dict(errors=errors, observed_composition=False, observed_full=False,
                  panel_multilayer_swaps=display_swaps(main))
    try:
        k = record(lines, 'manet-c30: CA23 k ', KERNEL)
        k22 = record(lines, 'manet-c30: CA22 k ', KERNEL) if 'manet-c30: CA22 k ' in main else None
        summaries = [s for s in lines if s.startswith('manet-ca23: sent=')]
        u = record(summaries, 'manet-ca23: ', CLIENT)
        image_lines = [s for s in lines if s.startswith('manet-ca23: image_calls=')]
        images = record(image_lines, 'manet-ca23: ', IMAGES)
        groups = [record(lines, f'manet-ca23: g={i} ', GROUP) for i in range(3)]
        if 'manet-z76' in main:
            result['spans76']={p:record(lines,f'manet-z76: p={p} ',
                'poly temp scaled large armed raw trim clear solid range alias conflict') for p in (4,6,8)}
            result['gpu76']={p:record(lines,f'manet-z76g: p={p} ',
                'jobs ok area used mixed zoom intermediate cpu stale us peak') for p in (4,6,8)}
            result['history76']=record(lines,'manet-z76h: ','skipped')
        if 'manet-z77:' in main:
            result['scaled77']={p:record(lines,f'manet-z77: p={p} ',
                'scaled_large armed staged submitted') for p in (4,6,8)}
            if 'gpu76' not in result:raise ValueError('missing live counters')
        clips=clip_jobs(main,u)
        if clips:result['two_row']=clips
        texture = None
        if require_texture or 'manet-ca24:' in main:
            texture = record(lines, 'manet-ca24: ',
                             'begins invalid samples exact pairs conflicts complete sent audited rows first reuse '
                             'pixels chains chain_ok skipped nomem linked chain_first chain_reuse')
    except ValueError as error:
        errors.append(str(error))
        return result

    def check(condition, reason):
        if not condition:
            errors.append(reason)

    check(sum(s.startswith('manet-ca23: g=') for s in lines) == 3, 'extra group')
    check('manet-ca23: busy' not in main and 'manet-ca23: unfinished' not in main, 'unfinished')
    submitted = k['submitted'] + (k22['submitted'] if k22 else 0)
    check(submitted <= LIMIT, 'shared queue limit')
    check(u['sent'] == u['ok'] + u['failed'] and u['sent'] <= LIMIT, 'client replies')
    check(u['ok'] <= k['done'] <= k['submitted'] <= u['sent'], 'kernel replies')
    # A GPU job retired after its caller timed out belongs to both counters.
    check(k['timeout'] + u['ok'] <= k['submitted'] <= k['done'] + k['timeout'], 'drain')
    check(u['ok'] <= u['seq'] <= submitted and bool(u['seq']) == bool(u['ok']), 'sequence')
    check(u['ok'] <= u['pixels'] <= AREA * u['ok'], 'client area')
    extra = k['done'] - u['ok']
    check(extra <= k['pixels'] - u['pixels'] <= AREA * extra, 'unreturned area')
    check(u['bad'] == 0 and u['audit'] == u['ok'], 'pixel audit')

    extra76=[0,0,0]
    area76=ok76=0
    for p,r in result.get('gpu76',{}).items():
        info=result['spans76'][p]
        scale=result.get('scaled77',{}).get(p)
        small=0
        if scale:
            small=scale['submitted']
            check(small<=r['ok'] and small<=scale['armed']<=min(info['armed'],scale['scaled_large'])
                  and scale['scaled_large']<=min(info['large'],info['scaled'])
                  and 2048*small<=scale['staged'] and r['zoom']<=scale['staged']
                  and bool(r['zoom'])<=bool(small),f'scaled coverage {p}')
        extra76[int(p==8)]+=r['jobs']
        area76+=r['area']
        ok76+=r['ok']
        check(r['ok']==r['jobs']<=16 and r['ok']<=info['armed']<=info['large']<=info['poly']
              and max(info['scaled'],info['temp'])<=info['poly'] and not r['stale']
              and r['peak']<=r['us'] and 8192*(r['ok']-small)+2048*small<=r['area']<=816*1792*r['ok']
              and not r['area']%816 and max(r['mixed'],r['intermediate'],r['zoom'])<=r['used']<=r['area']
              and r['cpu']+r['used']+info['solid']+info['clear']+info['trim']<=info['raw'],
              f'current polygon phase {p}')
    for i, g in enumerate(groups):
        # Older clients counted a clipped request as queued, but never
        # added that pair to the group. Keep raw counters unchanged.
        separate=clips['groups'][i] if clips and g['queued']-extra76[i]>g['pairs'] else 0
        check(g['full'] <= g['queued']-extra76[i]-separate <= g['pairs'] and g['sources'] % 2 == 0
              and 2*g['pairs'] <= g['sources'], f'g{i} pair counts')
        check(512*g['full'] <= g['direct'] <= AREA*g['full'], f'g{i} direct area')
        if not texture or i==2:
            check(not (g['first'] % SPAN or g['reuse'] % SPAN), f'g{i} span size')

    def total(key):
        return sum(g[key] for g in groups)

    first, reuse, direct, full = (total(k) for k in ('first', 'reuse', 'direct', 'full'))
    check(total('queued') == u['sent'], 'group submissions')
    check(groups[2]['queued'] == 0, 'closed window')
    check(full == images['image_used'] <= images['image_jobs'] <= min(24, images['image_calls'], u['sent']),
          'whole writes')
    check(not images['packed_rows'] % ROWS, 'packed rows')
    packed = images['packed_rows'] // ROWS
    packed_pixels = images['packed_rows'] * SPAN
    if 'manet-z48: saved=' in main:
        max_span = 256 if 'manet-z51: rows=' in main else 255
        if max_span==256:
            history=record(lines,'manet-z51: ','rows chain area transparent forward final stack fixed busy')
            check(history['stack']<=history['forward']<=history['rows'] and
                  history['fixed']<=history['rows'] and history['stack']<=history['chain']<=history['rows'] and
                  96*history['forward']<=history['final']<=256*history['forward'] and
                  history['chain']<=history['transparent']<=history['area'] and
                  96*history['chain']<=history['area']<=256*history['chain'], 'cross-task rows')
            result['history']=history
        spans = record(lines, 'manet-z48: ', 'saved unique hits pixels alpha down span')
        check(spans['unique'] <= spans['saved'] <= images['packed_rows'] and
              spans['unique'] <= spans['hits'] and spans['down'] <= spans['hits'] and
              spans['hits'] <= spans['alpha'] <= spans['pixels'] and
              96*spans['hits'] <= spans['pixels'] <= max_span*spans['hits'] and
              spans['pixels'] <= first+reuse and 96*spans['unique'] <= first and
              (spans['hits'] >= 2 or not spans['span']), 'variable transparent spans')
        result['variable_spans'] = spans
        if 'manet-z49: first=' in main:
            chain = record(lines, 'manet-z49: ', 'first reuse tasks links area pad')
            check(chain['first']+chain['reuse']==spans['pixels'] and
                  96*spans['unique']<=chain['first']<=max_span*spans['unique'] and
                  96*(spans['hits']-spans['unique'])<=chain['reuse']<=max_span*(spans['hits']-spans['unique']) and
                  chain['links']<=chain['tasks']<=spans['hits'] and
                  96*chain['links']<=chain['area']<=max_span*chain['links'] and
                  chain['pad']<=160*images['packed_rows'], 'span chain')
            result['span_chain'] = chain
    texture_ok = texture_pixels = texture_first = 0
    if texture:
        t = texture
        texture_ok, texture_pixels, texture_first = t['audited'], t['pixels'], t['first']
        # c24_capture also blocks overlapping samples inside independent
        # c26 time buckets. Require every sample and pair to be accounted
        # for, and never infer a swap or adoption from a rejected bucket.
        bucket_only = False
        if t['conflicts'] and not t['begins'] and 'manet-z26: bucket ' in main:
            bucket = record(lines,'manet-z26: bucket ','samples exact pairs jobs hits')
            bucket_only = (all(bucket[k] == t[k] for k in ('samples','exact','pairs')) and
                           not any((bucket['jobs'],bucket['hits'],t['complete'],t['sent'])) and
                           2*t['conflicts'] <= t['pairs'])
            if bucket_only:
                result['bucket_conflicts'] = t['conflicts']
        check(not t['invalid'] and not t['nomem'] and
              (bucket_only or t['complete'] + t['conflicts'] <= t['begins']), 'swap boundaries')
        check(2*t['complete'] <= t['pairs'] and 2*t['pairs']-t['linked'] <= t['exact']
              and t['exact'] <= t['samples'] and t['rows'] <= t['pairs'], 'texture coverage')
        check(texture_ok <= t['sent'] <= min(24, t['complete'], u['sent']-images['image_jobs']-packed)
              and t['sent']-texture_ok <= u['failed'] and t['skipped']+t['sent']==t['complete'], 'texture jobs')
        check(2*texture_ok <= t['rows'] <= 1792*texture_ok and
              max(512*texture_ok,t['rows']) <= texture_pixels <= 828*t['rows'] and
              t['rows'] + 2*(t['complete']-texture_ok) <= t['pairs'], 'texture size')
        check(2*t['chains'] <= t['linked'] <= t['pairs']//2 and
              t['chain_ok'] <= min(t['chains'],texture_ok) and t['chains'] <= t['sent'] and
              t['chains']-t['chain_ok'] <= t['sent']-texture_ok and
              (not t['linked'] or texture_first>t['chain_first']) and
              t['chain_first'] <= min(texture_first,AREA*t['chain_ok']) and
              t['chain_reuse'] <= t['reuse'] and (not t['chain_reuse'] or t['chain_first']), 'texture chain')
        fresh, replay = first-texture_first, reuse-t['reuse']
        aligned = not (fresh % SPAN or replay % SPAN)
        if 'variable_spans' in result:
            # Only the joint total is logged for variable widths. Require
            # a feasible first/replay split with both fixed parts aligned.
            newly = spans['unique']
            again = spans['hits'] - newly
            total_var = spans['pixels']
            lo = max(96*newly, total_var-max_span*again, total_var-replay)
            hi = min(max_span*newly, total_var-96*again, fresh)
            aligned = (fresh+replay-total_var) % SPAN == 0 and lo+(fresh-lo)%SPAN <= hi
            if 'span_chain' in result:
                aligned = aligned and lo<=chain['first']<=hi and (fresh-chain['first'])%SPAN==0
        check(texture_first <= min(first,texture_pixels) and t['reuse'] <= reuse
              and aligned
              and (not t['reuse'] or texture_first)
              and (reuse == t['reuse'] or first > texture_first), 'texture adoption')
        result['texture'] = t
    target_ok = target_pixels = 0
    if 'manet-z32: lookups=' in main and 'manet-z33: sparse=' in main:
        target = record(lines, 'manet-z32: ',
                        'lookups bound sid direct multi conflict peak jobs whole ready hits pixels diff width height')
        rect = record(lines, 'manet-z33: ', 'sparse candidates overlap area opaque declined')
        check(target['ready'] == target['jobs'] <= rect['overlap'] <= rect['candidates'],
              'target replies')
        target_ok, target_pixels = target['ready'], rect['area']
        check(target['whole'] <= target_ok and
              target['whole'] * AREA + (target_ok-target['whole']) * 1024 <= target_pixels <= target_ok * AREA,
              'target area')
        result['target'] = target
        result['target_pixels'] = target_pixels
    live_ok = live_pixels = 0
    if 'manet-z36: mixed=' in main:
        live = record([s for s in lines if s.startswith('manet-z36: mixed=')], 'manet-z36: ',
                      'mixed attempt ok applied reject area used delay limit')
        live_ok, live_pixels = live['ok'], live['area']
        live_limit = 6
        if 'manet-z47: plain=' in main:
            flow = record(lines,'manet-z47: ',
                          'plain rows pixels fullrows blend priority overlap down span sampled checked')
            live_limit = 48
            check(flow['fullrows']*828 <= flow['pixels'] <= flow['rows']*828 and
                  (not flow['rows'] or flow['plain']), 'direct sampler')
            check(flow['down'] <= live['applied'] <= flow['overlap'] <= live['used'] and
                  (live['applied'] >= 2 or not flow['span']), 'transparent coverage')
            accounted = flow['checked'] + result.get('span_chain',{}).get('pad',0)
            check(flow['sampled'] <= u['ok'] and accounted <= u['pixels'] and
                  (flow['sampled'] or accounted==u['pixels']), 'audit coverage')
            result['flow'] = flow
        check(live['applied'] + live['reject'] == live_ok <= live['attempt'] <= live_limit and
              live['attempt'] <= live['mixed'] and live['attempt'] - live_ok <= u['failed'] + u['bad'],
              'live replies')
        check(32*live['applied'] <= live['used'] <= 828*live['applied'] and
              32*live['reject'] <= live_pixels-live['used'] <= 828*live['reject'], 'live area')
        result['live'] = live
    plane_ok = 0
    upstream100 = 0
    if 'manet-z100: ' in main:
        layer=record(lines,'manet-z100: ','candidates armed empty peak mixed invalid submitted applied replay stale')
        upstream100=layer['applied']
        direct101=0
        if 'manet-z101: ' in main:
            from manet_z101_trace import attempts
            result['trace101']=attempts(lines,layer)
            direct101=result['trace101']['direct']
        check(layer['empty']+layer['invalid']+upstream100+direct101==layer['armed']<=min(6,layer['candidates'])
              and upstream100==layer['submitted']<=2 and not layer['stale']
              and layer['peak']<=AREA and (not upstream100 or layer['peak']==AREA)
              and upstream100<=layer['mixed']<=upstream100*AREA
              and layer['replay']<=layer['invalid']*AREA,'intermediate layer integrity')
        result['intermediate100']=layer
    if 'manet-z41: trials=' in main:
        plane = record(lines, 'manet-z41: ',
                       'trials geometry valid busy skipped jobs ok mixed equal changed hits pixels diff whole elapsed')
        plane_ok = plane['ok']
        slots, reused = 2, 0
        if 'manet-z74: tiles=' in main:
            split = record(lines, 'manet-z74: ', 'tiles fresh reuse area used equal peak misses busy')
            rows72=[row for row in lines if row.startswith('manet-z72: candidates=')]
            budget=record(rows72, 'manet-z72: ', 'candidates rect local issued checked mixed used whole equal peak_us slow')
            check(budget['local']<=2 and budget['issued']<=4 and
                  budget['issued']+budget['local']==plane['jobs']+upstream100 and
                  upstream100<=budget['issued'] and
                  split['fresh']<=budget['checked']<=budget['issued'] and
                  split['fresh']+split['reuse']<=split['tiles'] and
                  split['reuse']<=15*split['fresh'] and
                  split['peak']<=split['used']<=split['area']<=AREA*split['fresh'] and
                  split['used']<=budget['used']<=plane['pixels'], 'tile attribution')
            slots += budget['issued']
            reused = split['reuse']
        check(plane['equal'] + plane['changed'] <= plane_ok <= plane['jobs'] <= slots and
              plane['mixed'] <= plane['jobs'] <= plane['valid'] <= plane['geometry'] <= plane['trials'],
              'polygon replies')
        copied = 0
        if 'manet-z44: s0=' in main:
            s = record(lines, 'manet-z44: ', 's0 s1 s2 s3 s4 direct identity copied pixels blends')
            check(s['copied'] <= s['identity'] <= s['direct'] <= sum(s[f's{i}'] for i in range(5))
                  and s['copied'] <= s['pixels'] <= 828*s['copied'], 'sampler copies')
            copied += s['pixels']
        if 'manet-z46: tables=' in main:
            r = record(lines, 'manet-z46: ', 'tables mode blend calls direct same pixels n0 n1 n2 n3')
            check(r['tables'] <= plane_ok + reused and (not r['calls'] or r['tables'])
                  and r['same'] <= r['direct'] <= r['calls'] == sum(r[f'n{i}'] for i in range(4))
                  and r['pixels'] <= 828*r['same'], 'nearest copies')
            copied += r['pixels']
        blended = plane['pixels'] - copied
        check(plane['whole'] <= plane_ok and plane['whole'] * AREA <= plane['pixels'] and
              plane['hits'] <= blended <= plane['hits']*828 and
              (not plane['pixels'] or plane_ok), 'polygon adoption')
        result['polygon_copy_pixels'] = copied
        result['polygon_blend_pixels'] = blended
        result['polygon'] = plane
    image_ok = u['ok'] - ok76 - packed - texture_ok - target_ok - live_ok - plane_ok - upstream100
    if clips:image_ok-=clips['count']
    plane_area = plane_ok*AREA
    if 'manet-z52: area=' in main:
        rect = record(lines, 'manet-z52: ', 'area partial complete solid full nonquad mask format size kind xy uv clip small')
        plane_area = rect['area']
        check(rect['partial'] <= plane_ok and rect['complete'] <= plane_ok and
              (plane_ok-rect['partial'])*AREA + rect['partial']*1024 <= plane_area <= plane_ok*AREA-rect['partial'],
              'rectangle area')
        check('polygon' in result and sum(rect[k] for k in 'mask format size kind xy uv clip small'.split()) +
              result['polygon']['geometry'] == result['polygon']['trials'], 'rectangle classification')
        result['rect52'] = rect
    if 'manet-z53: ' in main:
        pred = record([v for v in lines if v.startswith('manet-z53: multi=')], 'manet-z53: ',
                      'multi special surface other fmt1 unknown singleton rect missing opaqueOrEmpty saved uniform repeat sent used busy')
        calls = record([v for v in lines if v.startswith('manet-z53: multiCalls=')], 'manet-z53: ',
                       'multiCalls specialCalls surfaceCalls otherCalls outside')
        total = sum(pred[k] for k in ('multi','special','surface','other'))
        check(pred['singleton'] <= pred['unknown'] <= total - pred['fmt1'] and
              pred['uniform'] <= pred['saved'] and pred['rect'] <= total and
              pred['missing'] + pred['opaqueOrEmpty'] + pred['saved'] <= pred['rect'] and
              2*calls['outside'] <= sum(calls.values()), 'operand coverage')
        check(pred['sent'] <= pred['repeat'] <= pred['saved'] and pred['sent'] <= plane_ok and
              pred['used'] <= result.get('polygon_blend_pixels',0) and
              (not pred['used'] or pred['sent']), 'operand adoption')
        result.update(operands=pred, operand_calls=calls)
    if 'manet-z54: ' in main:
        delta = record([v for v in lines if v.startswith('manet-z54: fg=')], 'manet-z54: ',
                       'fg bg both same changed partial used cpu')
        classes = [record([v for v in lines if v.startswith(f'manet-z54: class={k} ')],
                          'manet-z54: ', 'class count opened over otherOffset varied') for k in range(4)]
        diffs = delta['fg']+delta['bg']+delta['both']
        check(diffs == result.get('polygon',{}).get('diff') and
              delta['same']+delta['changed'] <= 828*diffs, 'operand differences')
        check(delta['partial'] <= result.get('polygon',{}).get('hits',0) and
              delta['partial'] <= delta['used'] <= result.get('operands',{}).get('used',0) and
              delta['cpu'] >= delta['partial'] and delta['cpu']+delta['used'] <= 828*delta['partial'],
              'partial writeback')
        check(all(c['opened'] <= c['count'] and c['over']+c['varied'] <= c['count']
                  for c in classes), 'blend operators')
        result.update(delta54=delta, operators54=classes)
    if 'manet-z55: opened=' in main:
        extent=record([v for v in lines if v.startswith('manet-z55: opened=')], 'manet-z55: ',
                      'opened empty sparse small clear kept rows seen area peak jobs used')
        check(sum(extent[k] for k in ('empty','sparse','small','clear','kept'))==extent['opened'] and
              extent['opened']==result['operators54'][0]['opened'] and
              extent['rows']<=extent['seen']<=extent['rows']*828 and
              1024*extent['kept']<=extent['area']<=extent['seen'] and
              extent['jobs']<=extent['kept'] and extent['used']<=result['operands']['used'] and
              (not extent['used'] or extent['jobs']), 'multi-slot extent')
        result['extent55']=extent
    image_pixels = u['pixels'] - area76 - packed_pixels - texture_pixels - target_pixels - live_pixels - plane_area - upstream100*AREA
    if clips:image_pixels-=clips['area']
    check(full <= image_ok <= images['image_jobs'] and packed <= u['sent'] - images['image_jobs'],
          'whole and packed jobs')
    check(512*(image_ok-full) <= image_pixels-direct <= AREA*(image_ok-full), 'whole area')
    check(first + direct <= u['pixels'], 'first use area')
    check(first-texture_first <= packed_pixels, 'distinct row outputs')
    check(not reuse or first > 0, 'reuse without first use')
    adopted = first + direct + reuse
    result.update(kernel=k, kernel_ca22=k22, client=u, groups=groups, images=images,
                  packed_batches=packed, packed_pixels=packed_pixels, image_replies=image_ok, image_pixels=image_pixels,
                  gpu_first_pixels=first, direct_pixels=direct, reused_pixels=reuse,
                  new_pixels=first+direct, adopted_pixels=adopted, full_layers=full,
                  observed_composition=not errors and adopted > 0,
                  observed_full=not errors and full > 0)
    return result


def markdown(p):
    lines = ['### CoreAnimation 双层图像混合', '']
    if p['errors']:
        return lines + ['计数未通过交叉核对，无法验证桌面采用量。' + '、'.join(p['errors']), '']
    k, u, images = p['kernel'], p['client'], p['images']
    lines += [
        f"客户端发起 {u['sent']} 次请求，内核接收 {k['submitted']} 次，GPU 完成 {k['done']} 次混合，"
        f"输出 {k['pixels']:,} 个像素。调用超时 {k['timeout']} 次，最长调用 {u['worst']/1000:.2f} 毫秒。"
        f"回读并核对 {u['audit']} 批，客户端失败 {u['failed']} 次。", '',
        f"完整图像入口收到 {images['image_calls']} 次多行调用，提交 {images['image_jobs']} 批。"
        f"其中 {p['image_replies']} 批经 GPU 混合并通过校验，共 {p['image_pixels']:,} 个像素。"
        f"完整写回 {p['full_layers']} 次，共 {p['direct_pixels']:,} 个像素。", '',
        f"另有 {p['packed_batches']} 批独立片段通过回读，共 {images['packed_rows']:,} 行。"
        "每批打包 128 个独立的 256 像素片段。表中输入和候选对数包含片段批次，片段采用单独统计。", '',
        '| 阶段 | 捕获输入 | 候选对 | 请求 | 片段首次采用像素 | 片段复用像素 | 整层直接写回像素 | 完整写回次数 |',
        '|---|---:|---:|---:|---:|---:|---:|---:|']
    for label, group in zip(('前三次手势', '下滑', '下滑松开后'), p['groups']):
        lines.append('| ' + label + ' | ' + ' | '.join(f'{group[key]:,}' for key in GROUP.split()) + ' |')
    lines += ['', f"首次采用共 {p['new_pixels']:,} 个像素，含逐行采用和整层直接写回。"
              f"另复用 {p['reused_pixels']:,} 个像素。整层直接写回 {p['full_layers']} 次。"
              "GPU 计算完成后未被采用的输出和 CPU 回退均不计入。", '']
    if t := p.get('texture'):
        lines += [f"同一次交换内收齐 {t['complete']} 对纹理，提交 {t['sent']} 对，通过校验 {t['audited']} 对。"
                  f"其中逐行首次采用 {t['first']} 像素，复用 {t['reuse']} 像素，均已计入上表。"
                  f"三层串接提交 {t['chains']} 对，通过校验 {t['chain_ok']} 对，首次采用 {t['chain_first']} 像素，复用 {t['chain_reuse']} 像素。"
                  "逐行采用不能证明整层写回。", '']
    multi = p['panel_multilayer_swaps']
    lines.append(('缺少可核对的逐帧记录，送屏端多表面写入次数未知。' if multi is None else
                  f'独立核对驱动逐帧记录，手势期间送屏端收到多个表面的有效写入有 {multi} 次。') +
                 '图层大小可以小于屏幕，实际面板刷新率未知。')
    return lines + ['']


def report(version):
    if version not in ('z23','z24'):
        raise ValueError('expected z23 or z24')
    path, = DIST.glob(f'xnu-var53c37{version}-auto-startup-ram2c-container-t351*.log')
    raw = path.read_bytes()
    result = analyze(primary(live_transcript(raw.decode('utf8', 'replace'))[0]), require_texture=version=='z24')
    result.update(source=path.name, raw_sha256=sha256(raw).hexdigest())
    return result


if __name__ == '__main__':
    if len(sys.argv) > 2:
        raise SystemExit('use z23 or z24')
    version = sys.argv[1] if len(sys.argv) == 2 else 'z23'
    result = report(version)
    target = DIST / f'desktop-{version}-layers.json'
    target.write_text(json.dumps(result, indent=2), encoding='utf8')
    print(target)
    print(json.dumps(result))
    if result['errors']:
        raise SystemExit(1)
