"""Supplemental msprof replays with per-campaign binary and plan equality."""
from supplement_profiles import run
import sys
for v in sys.argv[1:]:
    if v=='p11':
        run(v,'native_standard_1','half_front','ar_front')
        for q in ['fp_front','cast_front','rot_front']:
            run(v,'device_standard_1',q,'ar_front')
    elif v=='p6':
        for q in ['D79','D853','rot']:
            run(v,'refined_joint_1',q,'ar_cube','refined_'+q)
            run(v,'refined_encode_1',q+'_encoder','ar_pack','refined_'+q+'_encoder')
    elif v=='p13':
        for sh in (1,2):
            name='formal_128_128_512_320_'+str(sh)+'_1'
            for q in ['fp_pair','rot_pair','cast_pair','rotprep_pair','fp_tuned','rot_local']:
                run(v,name,q,'ar_join' if q in ['rot_pair','cast_pair'] else 'ar_local' if q=='rot_local' else 'ar_cube' if q=='fp_tuned' else 'ar_pair','b'+str(sh)+'_'+q)
    elif v=='p15':
        for q in ['nd','nz','fp','cast','rot']:
            run(v,'grid_'+q,q+'_02','ar_cube',q+'_two_rings')
            entry=q+'_new'
            run(v,('native' if q in ['nd','nz'] else 'load')+'_1',entry,'ar_cube')
    elif v=='p16':
        for q in ['nd','nz','fp','cast','rot']:
            run(v,'grid_'+q,q+'_00','ar_cube',q+'_cycle')
            run(v,'grid_'+q,q+'_08','ar_cube',q+'_offset')
            run(v,('native' if q in ['nd','nz'] else 'load')+'_1',q+'_new','ar_cube')
    elif v=='p19':
        for n in (1024,4096,8192):
            for q in ['w64','scaled','adaptive']:
                stem='device_'+str(n)+'_1'
                run(v,stem,q+'_tail','ar_tail',q+'_tail_'+str(n))
                if n==8192:
                    run(v,stem,q+'_match','ar_merge',q+'_merge')
                    run(v,stem,q+'_match','ar_cube',q+'_match')
                    if q!='w64':run(v,stem,q+'_match','ar_ctrl',q+'_cross')
    elif v=='p18':
        for q in ['half','fp','cast','rot']:
            for tag in ['030','011','022','033']:
                run(v,'grid_'+q+'_1',q+'_'+tag,'ar_cube',q+'_'+tag)
            if q=='half':
                run(v,'native_1','pk_new','ar_cube')
                run(v,'native_1','encode_direct','ar_pack')
            else:
                run(v,'pure_1',q+'_new','ar_cube',q+'_pure')
                run(v,'joint_1',q+'_new','ar_cube',q+'_joint')
                run(v,'prepare_1',q+'_direct','ar_pack',q+'_encode')
    elif v=='p21':
        for q in ['nd','nz','fp','cast','rot']:
            scope=int(q in ['nz','cast','rot'])
            for tag in ('0040','0041','0042'):
                run(v,'grid_'+q+'_'+str(scope),q+'_'+tag,'ar_cube',q+'_'+tag)
            for suffix in ('pin','group'):
                run(v,('native' if q in ['nd','nz'] else 'pure')+'_1',q+'_'+suffix,'ar_cube')
            if q in ('cast','rot'):
                run(v,'joint_1',q+'_pin','ar_cube',q+'_pin_joint')
    elif v=='p22':
        for q in ['nd','nz','fp','cast','rot']:
            scope=int(q in ('nz','cast','rot'))
            for suffix in ('rect','usual'):
                run(v,('native' if q in ['nd','nz'] else 'pure')+'_1',q+'_'+suffix,'ar_rect')
            if q in ('cast','rot'):
                run(v,'joint_1',q+'_rect','ar_rect',q+'_rect_joint')
                run(v,'joint_1',q+'_rect','ar_retile',q+'_retile')
            if q=='nz':
                run(v,'native_1','packed_rect','ar_retile','nz_retile')
            for tag in ['20','40','60']:
                run(v,'grid_'+q+'_'+str(scope),q+'_'+tag,'ar_rect',q+'_'+tag)
    elif v=='p23':
        for q in ('W64','WD64','W69','WD69','W86','WD86','rot','L69','L86'):
            run(v,'device_1',q,'ar_tail' if q.startswith('W') else 'ar_cube')
            if q in ('W69','WD69','L69'):
                run(v,'device_1',q,'ar_pack',q+'_encode')
    elif v=='p24':
        for n in (1024,4096,8192):
            stem='device_'+str(n)+'_1'
            run(v,stem,'term_ring','ar_terms','ring_'+str(n))
            run(v,stem,'term_array','ar_sum3','merge_'+str(n))
            if n==8192:
                run(v,stem,'term_array','ar_cube','array_first')
                run(v,stem,'term_ring','ar_pack','ring_encode')
                for q in ['guard_ring','left_ring','s0_ring']:
                    run(v,stem,q,'ar_terms')
                run(v,stem,'scaled_tail','ar_tail')
                for q in ['rot','fp','cast']:run(v,stem,q,'ar_cube')
    elif v=='p25':
        for q,stem in [('nd','native_1'),('fp','device_1')]:
            for key in ['hybrid','mask1','mask2','mask3']:
                for kernel in ['ar_head','ar_suffix']:
                    run(v,stem,q+'_'+key,kernel,q+'_'+key+'_'+kernel)
            for kernel in ['ar_pack','ar_cube','ar_suffix']:
                run(v,stem,q+'_serial',kernel,q+'_serial_'+kernel)
            run(v,stem,'half_nd' if q=='nd' else 'fp','ar_cube',q+'_base')
    else: raise KeyError(v)
